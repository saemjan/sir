#include "machine_ir.h"

#include <stdio.h>
#include <string.h>

#define CHECK(condition)                                                       \
    do {                                                                       \
        if (!(condition)) {                                                    \
            (void)fprintf(stderr, "check failed at line %d: %s\n", __LINE__,  \
                          #condition);                                         \
            return 1;                                                          \
        }                                                                      \
    } while (0)

static int make_sample_program(qcos_mir_program_t *program)
{
    CHECK(qcos_mir_init(program) == QCOS_MIR_OK);
    CHECK(qcos_mir_add(program, &(qcos_mir_instruction_t){
        QCOS_MIR_CONST_I32, 0u, 0u, 0u, 4
    }) == QCOS_MIR_OK);
    CHECK(qcos_mir_add(program, &(qcos_mir_instruction_t){
        QCOS_MIR_CONST_I32, 1u, 0u, 0u, 6
    }) == QCOS_MIR_OK);
    CHECK(qcos_mir_add(program, &(qcos_mir_instruction_t){
        QCOS_MIR_MUL_I32, 2u, 0u, 1u, 0
    }) == QCOS_MIR_OK);
    CHECK(qcos_mir_add(program, &(qcos_mir_instruction_t){
        QCOS_MIR_CONST_I32, 3u, 0u, 0u, 2
    }) == QCOS_MIR_OK);
    CHECK(qcos_mir_add(program, &(qcos_mir_instruction_t){
        QCOS_MIR_ADD_I32, 4u, 2u, 3u, 0
    }) == QCOS_MIR_OK);
    CHECK(qcos_mir_add(program, &(qcos_mir_instruction_t){
        QCOS_MIR_CONST_I32, 5u, 0u, 0u, 4
    }) == QCOS_MIR_OK);
    CHECK(qcos_mir_add(program, &(qcos_mir_instruction_t){
        QCOS_MIR_SUB_I32, 6u, 4u, 5u, 0
    }) == QCOS_MIR_OK);
    CHECK(qcos_mir_add(program, &(qcos_mir_instruction_t){
        QCOS_MIR_MOVE_I32, 7u, 6u, 0u, 0
    }) == QCOS_MIR_OK);
    CHECK(qcos_mir_add(program, &(qcos_mir_instruction_t){
        QCOS_MIR_RETURN_I32, 0u, 7u, 0u, 0
    }) == QCOS_MIR_OK);
    return 0;
}

int main(void)
{
    qcos_mir_program_t program;
    qcos_mir_program_t decoded;
    qcos_mir_program_t unchanged;
    uint8_t wire[QCOS_MIR_WIRE_MAX_SIZE];
    uint8_t repeated[QCOS_MIR_WIRE_MAX_SIZE];
    uint8_t short_buffer[QCOS_MIR_WIRE_HEADER_SIZE +
                         QCOS_MIR_WIRE_INSTRUCTION_SIZE];
    uint32_t written;
    uint32_t repeated_written;
    int32_t result;

    CHECK(make_sample_program(&program) == 0);
    CHECK(qcos_mir_validate(&program) == QCOS_MIR_OK);
    result = -99;
    CHECK(qcos_mir_execute(&program, &result) == QCOS_MIR_OK);
    CHECK(result == 22);

    CHECK(qcos_mir_encode(&program, wire, sizeof(wire), &written) ==
          QCOS_MIR_OK);
    CHECK(written == QCOS_MIR_WIRE_HEADER_SIZE +
                         9u * QCOS_MIR_WIRE_INSTRUCTION_SIZE);
    CHECK(memcmp(wire, "QMIR", 4u) == 0);
    CHECK(wire[4] == 1u && wire[5] == 0u &&
          wire[6] == 0u && wire[7] == 0u);
    CHECK(wire[8] == 9u && wire[9] == 0u &&
          wire[10] == 0u && wire[11] == 0u);
    result = -99;
    CHECK(qcos_mir_execute_wire(wire, written, &result) == QCOS_MIR_OK);
    CHECK(result == 22);
    CHECK(qcos_mir_decode(wire, written, &decoded) == QCOS_MIR_OK);
    CHECK(qcos_mir_encode(&decoded, repeated, sizeof(repeated),
                          &repeated_written) == QCOS_MIR_OK);
    CHECK(repeated_written == written);
    CHECK(memcmp(wire, repeated, written) == 0);

    (void)memset(short_buffer, 0xa5, sizeof(short_buffer));
    written = 0u;
    CHECK(qcos_mir_encode(&program, short_buffer, sizeof(short_buffer) - 1u,
                          &written) == QCOS_MIR_BUFFER_TOO_SMALL);
    CHECK(written == QCOS_MIR_WIRE_HEADER_SIZE +
                         9u * QCOS_MIR_WIRE_INSTRUCTION_SIZE);
    {
        uint32_t index;
        for (index = 0u; index < sizeof(short_buffer); ++index) {
            CHECK(short_buffer[index] == 0xa5u);
        }
    }
    CHECK(qcos_mir_encode(&program, wire, sizeof(wire), NULL) ==
          QCOS_MIR_INVALID);

    unchanged = decoded;
    CHECK(qcos_mir_decode(wire, written - 1u, &decoded) == QCOS_MIR_INVALID);
    CHECK(memcmp(&decoded, &unchanged, sizeof(decoded)) == 0);
    wire[4] = 2u;
    CHECK(qcos_mir_decode(wire, written, &decoded) ==
          QCOS_MIR_VERSION_UNSUPPORTED);
    wire[4] = 1u;

    program.instructions[4].source_a = 9u;
    CHECK(qcos_mir_validate(&program) == QCOS_MIR_INVALID);
    CHECK(qcos_mir_encode(&program, repeated, sizeof(repeated), &written) ==
          QCOS_MIR_INVALID);
    program.instructions[4].source_a = 2u;
    program.instructions[0].destination = QCOS_MIR_REGISTER_COUNT;
    CHECK(qcos_mir_validate(&program) == QCOS_MIR_INVALID);
    program.instructions[0].destination = 0u;

    CHECK(qcos_mir_init(&program) == QCOS_MIR_OK);
    CHECK(qcos_mir_add(&program, &(qcos_mir_instruction_t){
        QCOS_MIR_CONST_I32, 0u, 0u, 0u, INT32_MAX
    }) == QCOS_MIR_OK);
    CHECK(qcos_mir_add(&program, &(qcos_mir_instruction_t){
        QCOS_MIR_CONST_I32, 1u, 0u, 0u, 1
    }) == QCOS_MIR_OK);
    CHECK(qcos_mir_add(&program, &(qcos_mir_instruction_t){
        QCOS_MIR_ADD_I32, 2u, 0u, 1u, 0
    }) == QCOS_MIR_OK);
    CHECK(qcos_mir_add(&program, &(qcos_mir_instruction_t){
        QCOS_MIR_RETURN_I32, 0u, 2u, 0u, 0
    }) == QCOS_MIR_OK);
    result = 123;
    CHECK(qcos_mir_execute(&program, &result) == QCOS_MIR_OVERFLOW);
    CHECK(result == 123);

    CHECK(qcos_mir_init(&program) == QCOS_MIR_OK);
    CHECK(qcos_mir_add(&program, &(qcos_mir_instruction_t){
        QCOS_MIR_CONST_I32, 0u, 0u, 0u, INT32_MIN
    }) == QCOS_MIR_OK);
    CHECK(qcos_mir_add(&program, &(qcos_mir_instruction_t){
        QCOS_MIR_CONST_I32, 1u, 0u, 0u, 1
    }) == QCOS_MIR_OK);
    CHECK(qcos_mir_add(&program, &(qcos_mir_instruction_t){
        QCOS_MIR_SUB_I32, 2u, 0u, 1u, 0
    }) == QCOS_MIR_OK);
    CHECK(qcos_mir_add(&program, &(qcos_mir_instruction_t){
        QCOS_MIR_RETURN_I32, 0u, 2u, 0u, 0
    }) == QCOS_MIR_OK);
    CHECK(qcos_mir_execute(&program, &result) == QCOS_MIR_OVERFLOW);
    CHECK(result == 123);

    CHECK(qcos_mir_init(&program) == QCOS_MIR_OK);
    CHECK(qcos_mir_add(&program, &(qcos_mir_instruction_t){
        QCOS_MIR_CONST_I32, 0u, 0u, 0u, INT32_MAX
    }) == QCOS_MIR_OK);
    CHECK(qcos_mir_add(&program, &(qcos_mir_instruction_t){
        QCOS_MIR_CONST_I32, 1u, 0u, 0u, 2
    }) == QCOS_MIR_OK);
    CHECK(qcos_mir_add(&program, &(qcos_mir_instruction_t){
        QCOS_MIR_MUL_I32, 2u, 0u, 1u, 0
    }) == QCOS_MIR_OK);
    CHECK(qcos_mir_add(&program, &(qcos_mir_instruction_t){
        QCOS_MIR_RETURN_I32, 0u, 2u, 0u, 0
    }) == QCOS_MIR_OK);
    CHECK(qcos_mir_execute(&program, &result) == QCOS_MIR_OVERFLOW);
    CHECK(result == 123);

    CHECK(qcos_mir_init(&program) == QCOS_MIR_OK);
    CHECK(qcos_mir_add(&program, &(qcos_mir_instruction_t){
        QCOS_MIR_CONST_I32, 0u, 0u, 0u, -1
    }) == QCOS_MIR_OK);
    CHECK(qcos_mir_add(&program, &(qcos_mir_instruction_t){
        QCOS_MIR_RETURN_I32, 0u, 0u, 0u, 0
    }) == QCOS_MIR_OK);
    CHECK(qcos_mir_encode(&program, wire, sizeof(wire), &written) ==
          QCOS_MIR_OK);
    CHECK(wire[QCOS_MIR_WIRE_HEADER_SIZE + 16u] == 0xffu);
    CHECK(wire[QCOS_MIR_WIRE_HEADER_SIZE + 17u] == 0xffu);
    CHECK(wire[QCOS_MIR_WIRE_HEADER_SIZE + 18u] == 0xffu);
    CHECK(wire[QCOS_MIR_WIRE_HEADER_SIZE + 19u] == 0xffu);
    CHECK(qcos_mir_decode(wire, written, &decoded) == QCOS_MIR_OK);
    result = 0;
    CHECK(qcos_mir_execute(&decoded, &result) == QCOS_MIR_OK);
    CHECK(result == -1);

    CHECK(qcos_mir_init(&program) == QCOS_MIR_OK);
    CHECK(qcos_mir_add(&program, &(qcos_mir_instruction_t){
        QCOS_MIR_RETURN_I32, 0u, 0u, 0u, 0
    }) == QCOS_MIR_OK);
    CHECK(qcos_mir_validate(&program) == QCOS_MIR_INVALID);
    CHECK(qcos_mir_init(&program) == QCOS_MIR_OK);
    CHECK(qcos_mir_add(&program, &((qcos_mir_instruction_t){
        QCOS_MIR_CONST_I32, 0u, 0u, 0u, 1
    })) == QCOS_MIR_OK);
    CHECK(qcos_mir_add(&program, &((qcos_mir_instruction_t){
        QCOS_MIR_RETURN_I32, 0u, 0u, 0u, 0
    })) == QCOS_MIR_OK);
    CHECK(qcos_mir_validate(&program) == QCOS_MIR_OK);
    while (program.instruction_count < QCOS_MIR_MAX_INSTRUCTIONS) {
        CHECK(qcos_mir_add(&program, &((qcos_mir_instruction_t){
            QCOS_MIR_MOVE_I32, 0u, 0u, 0u, 0
        })) == QCOS_MIR_OK);
    }
    CHECK(qcos_mir_add(&program, &((qcos_mir_instruction_t){
        QCOS_MIR_MOVE_I32, 0u, 0u, 0u, 0
    })) == QCOS_MIR_CAPACITY);

    CHECK(qcos_mir_execute(NULL, &result) == QCOS_MIR_INVALID);
    CHECK(qcos_mir_execute(&program, NULL) == QCOS_MIR_INVALID);
    (void)puts("C17 Machine IR: all checks passed");
    return 0;
}
