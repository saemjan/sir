#include "machine_ir.h"

#include <limits.h>
#include <stddef.h>
#include <string.h>

static void write_u32_le(uint8_t *output, uint32_t value)
{
    output[0] = (uint8_t)(value & UINT32_C(0xff));
    output[1] = (uint8_t)((value >> 8) & UINT32_C(0xff));
    output[2] = (uint8_t)((value >> 16) & UINT32_C(0xff));
    output[3] = (uint8_t)((value >> 24) & UINT32_C(0xff));
}

static uint32_t read_u32_le(const uint8_t *input)
{
    return (uint32_t)input[0] |
           ((uint32_t)input[1] << 8) |
           ((uint32_t)input[2] << 16) |
           ((uint32_t)input[3] << 24);
}

static int32_t read_i32_le(const uint8_t *input)
{
    const uint32_t bits = read_u32_le(input);

    if (bits <= INT32_MAX) {
        return (int32_t)bits;
    }
    return -1 - (int32_t)(UINT32_MAX - bits);
}

qcos_mir_status_t qcos_mir_init(qcos_mir_program_t *program)
{
    if (program == NULL) {
        return QCOS_MIR_INVALID;
    }
    (void)memset(program, 0, sizeof(*program));
    program->version = QCOS_MIR_VERSION;
    return QCOS_MIR_OK;
}

qcos_mir_status_t qcos_mir_add(qcos_mir_program_t *program,
                               const qcos_mir_instruction_t *instruction)
{
    if (program == NULL || instruction == NULL ||
        program->version != QCOS_MIR_VERSION ||
        program->instruction_count > QCOS_MIR_MAX_INSTRUCTIONS) {
        return QCOS_MIR_INVALID;
    }
    if (program->instruction_count == QCOS_MIR_MAX_INSTRUCTIONS) {
        return QCOS_MIR_CAPACITY;
    }
    program->instructions[program->instruction_count] = *instruction;
    ++program->instruction_count;
    return QCOS_MIR_OK;
}

qcos_mir_status_t qcos_mir_validate(const qcos_mir_program_t *program)
{
    uint8_t initialized[QCOS_MIR_REGISTER_COUNT] = {0u};
    uint32_t index;

    if (program == NULL || program->version != QCOS_MIR_VERSION ||
        program->instruction_count == 0u ||
        program->instruction_count > QCOS_MIR_MAX_INSTRUCTIONS) {
        return QCOS_MIR_INVALID;
    }

    for (index = 0u; index < program->instruction_count; ++index) {
        const qcos_mir_instruction_t *instruction =
            &program->instructions[index];
        const int is_last = index + 1u == program->instruction_count;

        switch (instruction->opcode) {
        case QCOS_MIR_CONST_I32:
            if (instruction->destination >= QCOS_MIR_REGISTER_COUNT ||
                instruction->source_a != 0u ||
                instruction->source_b != 0u) {
                return QCOS_MIR_INVALID;
            }
            initialized[instruction->destination] = 1u;
            break;
        case QCOS_MIR_ADD_I32:
        case QCOS_MIR_SUB_I32:
        case QCOS_MIR_MUL_I32:
            if (instruction->destination >= QCOS_MIR_REGISTER_COUNT ||
                instruction->source_a >= QCOS_MIR_REGISTER_COUNT ||
                instruction->source_b >= QCOS_MIR_REGISTER_COUNT ||
                instruction->immediate != 0 ||
                initialized[instruction->source_a] == 0u ||
                initialized[instruction->source_b] == 0u) {
                return QCOS_MIR_INVALID;
            }
            initialized[instruction->destination] = 1u;
            break;
        case QCOS_MIR_MOVE_I32:
            if (instruction->destination >= QCOS_MIR_REGISTER_COUNT ||
                instruction->source_a >= QCOS_MIR_REGISTER_COUNT ||
                instruction->source_b != 0u || instruction->immediate != 0 ||
                initialized[instruction->source_a] == 0u) {
                return QCOS_MIR_INVALID;
            }
            initialized[instruction->destination] = 1u;
            break;
        case QCOS_MIR_RETURN_I32:
            if (!is_last || instruction->destination != 0u ||
                instruction->source_a >= QCOS_MIR_REGISTER_COUNT ||
                instruction->source_b != 0u || instruction->immediate != 0 ||
                initialized[instruction->source_a] == 0u) {
                return QCOS_MIR_INVALID;
            }
            break;
        default:
            return QCOS_MIR_INVALID;
        }
    }

    return program->instructions[program->instruction_count - 1u].opcode ==
                   QCOS_MIR_RETURN_I32
               ? QCOS_MIR_OK
               : QCOS_MIR_INVALID;
}

qcos_mir_status_t qcos_mir_execute(const qcos_mir_program_t *program,
                                   int32_t *result)
{
    int32_t registers[QCOS_MIR_REGISTER_COUNT] = {0};
    int32_t final_result;
    uint32_t index;
    qcos_mir_status_t status;

    if (result == NULL) {
        return QCOS_MIR_INVALID;
    }
    status = qcos_mir_validate(program);
    if (status != QCOS_MIR_OK) {
        return status;
    }

    for (index = 0u; index < program->instruction_count; ++index) {
        const qcos_mir_instruction_t *instruction =
            &program->instructions[index];
        int64_t value;

        switch (instruction->opcode) {
        case QCOS_MIR_CONST_I32:
            registers[instruction->destination] = instruction->immediate;
            break;
        case QCOS_MIR_ADD_I32:
            value = (int64_t)registers[instruction->source_a] +
                    registers[instruction->source_b];
            if (value < INT32_MIN || value > INT32_MAX) {
                return QCOS_MIR_OVERFLOW;
            }
            registers[instruction->destination] = (int32_t)value;
            break;
        case QCOS_MIR_SUB_I32:
            value = (int64_t)registers[instruction->source_a] -
                    registers[instruction->source_b];
            if (value < INT32_MIN || value > INT32_MAX) {
                return QCOS_MIR_OVERFLOW;
            }
            registers[instruction->destination] = (int32_t)value;
            break;
        case QCOS_MIR_MUL_I32:
            value = (int64_t)registers[instruction->source_a] *
                    registers[instruction->source_b];
            if (value < INT32_MIN || value > INT32_MAX) {
                return QCOS_MIR_OVERFLOW;
            }
            registers[instruction->destination] = (int32_t)value;
            break;
        case QCOS_MIR_MOVE_I32:
            registers[instruction->destination] =
                registers[instruction->source_a];
            break;
        case QCOS_MIR_RETURN_I32:
            final_result = registers[instruction->source_a];
            *result = final_result;
            return QCOS_MIR_OK;
        default:
            return QCOS_MIR_INVALID;
        }
    }

    return QCOS_MIR_INVALID;
}

qcos_mir_status_t qcos_mir_encode(const qcos_mir_program_t *program,
                                  uint8_t *output,
                                  uint32_t output_capacity,
                                  uint32_t *written)
{
    uint8_t encoded[QCOS_MIR_WIRE_MAX_SIZE];
    uint32_t required;
    uint32_t offset;
    uint32_t index;
    qcos_mir_status_t status;

    if (written == NULL) {
        return QCOS_MIR_INVALID;
    }
    *written = 0u;
    if (output == NULL) {
        return QCOS_MIR_INVALID;
    }
    status = qcos_mir_validate(program);
    if (status != QCOS_MIR_OK) {
        return status;
    }

    required = QCOS_MIR_WIRE_HEADER_SIZE +
               program->instruction_count * QCOS_MIR_WIRE_INSTRUCTION_SIZE;
    if (output_capacity < required) {
        *written = required;
        return QCOS_MIR_BUFFER_TOO_SMALL;
    }

    encoded[0] = (uint8_t)'Q';
    encoded[1] = (uint8_t)'M';
    encoded[2] = (uint8_t)'I';
    encoded[3] = (uint8_t)'R';
    write_u32_le(encoded + 4u, program->version);
    write_u32_le(encoded + 8u, program->instruction_count);
    offset = QCOS_MIR_WIRE_HEADER_SIZE;
    for (index = 0u; index < program->instruction_count; ++index) {
        const qcos_mir_instruction_t *instruction =
            &program->instructions[index];
        write_u32_le(encoded + offset, instruction->opcode);
        write_u32_le(encoded + offset + 4u, instruction->destination);
        write_u32_le(encoded + offset + 8u, instruction->source_a);
        write_u32_le(encoded + offset + 12u, instruction->source_b);
        write_u32_le(encoded + offset + 16u,
                     (uint32_t)instruction->immediate);
        offset += QCOS_MIR_WIRE_INSTRUCTION_SIZE;
    }

    (void)memcpy(output, encoded, required);
    *written = required;
    return QCOS_MIR_OK;
}

qcos_mir_status_t qcos_mir_decode(const uint8_t *input,
                                  uint32_t input_size,
                                  qcos_mir_program_t *program)
{
    qcos_mir_program_t decoded;
    uint32_t instruction_count;
    uint32_t expected_size;
    uint32_t offset;
    uint32_t index;
    qcos_mir_status_t status;

    if (input == NULL || program == NULL ||
        input_size < QCOS_MIR_WIRE_HEADER_SIZE) {
        return QCOS_MIR_INVALID;
    }
    if (input[0] != (uint8_t)'Q' || input[1] != (uint8_t)'M' ||
        input[2] != (uint8_t)'I' || input[3] != (uint8_t)'R') {
        return QCOS_MIR_INVALID;
    }
    if (read_u32_le(input + 4u) != QCOS_MIR_VERSION) {
        return QCOS_MIR_VERSION_UNSUPPORTED;
    }
    instruction_count = read_u32_le(input + 8u);
    if (instruction_count == 0u ||
        instruction_count > QCOS_MIR_MAX_INSTRUCTIONS) {
        return QCOS_MIR_INVALID;
    }
    expected_size = QCOS_MIR_WIRE_HEADER_SIZE +
                    instruction_count * QCOS_MIR_WIRE_INSTRUCTION_SIZE;
    if (input_size != expected_size) {
        return QCOS_MIR_INVALID;
    }

    (void)qcos_mir_init(&decoded);
    decoded.instruction_count = instruction_count;
    offset = QCOS_MIR_WIRE_HEADER_SIZE;
    for (index = 0u; index < instruction_count; ++index) {
        qcos_mir_instruction_t *instruction = &decoded.instructions[index];
        instruction->opcode = read_u32_le(input + offset);
        instruction->destination = read_u32_le(input + offset + 4u);
        instruction->source_a = read_u32_le(input + offset + 8u);
        instruction->source_b = read_u32_le(input + offset + 12u);
        instruction->immediate = read_i32_le(input + offset + 16u);
        offset += QCOS_MIR_WIRE_INSTRUCTION_SIZE;
    }
    status = qcos_mir_validate(&decoded);
    if (status != QCOS_MIR_OK) {
        return status;
    }
    *program = decoded;
    return QCOS_MIR_OK;
}

qcos_mir_status_t qcos_mir_execute_wire(const uint8_t *input,
                                        uint32_t input_size,
                                        int32_t *result)
{
    qcos_mir_program_t program;
    qcos_mir_status_t status;

    if (result == NULL) {
        return QCOS_MIR_INVALID;
    }
    status = qcos_mir_decode(input, input_size, &program);
    if (status != QCOS_MIR_OK) {
        return status;
    }
    return qcos_mir_execute(&program, result);
}
