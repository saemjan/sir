#ifndef QCOS_MACHINE_IR_H
#define QCOS_MACHINE_IR_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define QCOS_MIR_VERSION 1u
#define QCOS_MIR_REGISTER_COUNT 16u
#define QCOS_MIR_MAX_INSTRUCTIONS 64u
#define QCOS_MIR_WIRE_HEADER_SIZE 12u
#define QCOS_MIR_WIRE_INSTRUCTION_SIZE 20u
#define QCOS_MIR_WIRE_MAX_SIZE \
    (QCOS_MIR_WIRE_HEADER_SIZE + \
     QCOS_MIR_MAX_INSTRUCTIONS * QCOS_MIR_WIRE_INSTRUCTION_SIZE)

typedef enum {
    QCOS_MIR_OK = 0,
    QCOS_MIR_INVALID = 1,
    QCOS_MIR_CAPACITY = 2,
    QCOS_MIR_BUFFER_TOO_SMALL = 3,
    QCOS_MIR_VERSION_UNSUPPORTED = 4,
    QCOS_MIR_OVERFLOW = 5
} qcos_mir_status_t;

typedef enum {
    QCOS_MIR_CONST_I32 = 1,
    QCOS_MIR_ADD_I32 = 2,
    QCOS_MIR_SUB_I32 = 3,
    QCOS_MIR_MUL_I32 = 4,
    QCOS_MIR_MOVE_I32 = 5,
    QCOS_MIR_RETURN_I32 = 6
} qcos_mir_opcode_t;

typedef struct {
    uint32_t opcode;
    uint32_t destination;
    uint32_t source_a;
    uint32_t source_b;
    int32_t immediate;
} qcos_mir_instruction_t;

typedef struct {
    uint32_t version;
    uint32_t instruction_count;
    qcos_mir_instruction_t instructions[QCOS_MIR_MAX_INSTRUCTIONS];
} qcos_mir_program_t;

qcos_mir_status_t qcos_mir_init(qcos_mir_program_t *program);

qcos_mir_status_t qcos_mir_add(qcos_mir_program_t *program,
                               const qcos_mir_instruction_t *instruction);

qcos_mir_status_t qcos_mir_validate(const qcos_mir_program_t *program);

qcos_mir_status_t qcos_mir_execute(const qcos_mir_program_t *program,
                                   int32_t *result);

/*
 * QMIR v1 is a 12-byte header ("QMIR", u32 version, u32 count) followed by
 * count 20-byte instructions (u32 opcode/dst/src_a/src_b, i32 immediate),
 * all little-endian.
 */
/*
 * `written` must not overlap any other argument, and `output` must not
 * overlap `program`. On invalid input or insufficient capacity, output is
 * unchanged.
 */
qcos_mir_status_t qcos_mir_encode(const qcos_mir_program_t *program,
                                  uint8_t *output,
                                  uint32_t output_capacity,
                                  uint32_t *written);

qcos_mir_status_t qcos_mir_decode(const uint8_t *input,
                                  uint32_t input_size,
                                  qcos_mir_program_t *program);

/*
 * The serialized entry point lets callers avoid depending on native struct
 * layout. `result` must not overlap `input`.
 */
qcos_mir_status_t qcos_mir_execute_wire(const uint8_t *input,
                                        uint32_t input_size,
                                        int32_t *result);

#ifdef __cplusplus
}
#endif

#endif
