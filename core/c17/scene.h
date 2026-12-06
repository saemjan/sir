#ifndef QCOS_SCENE_H
#define QCOS_SCENE_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define QCOS_SCENE_MAX_OBJECTS 128u
#define QCOS_SCENE_MAX_DIMENSION 8192u
#define QCOS_SCENE_COORD_MAX 1000000
#define QCOS_SCENE_MAX_STROKE 10000
#define QCOS_SCENE_MAX_FPS 120u
#define QCOS_SCENE_MAX_DURATION_MS 600000u
#define QCOS_SCENE_WIRE_HEADER_SIZE 28u
#define QCOS_SCENE_WIRE_OBJECT_SIZE 44u
#define QCOS_SCENE_WIRE_MAX_SIZE \
    (QCOS_SCENE_WIRE_HEADER_SIZE + \
     QCOS_SCENE_MAX_OBJECTS * QCOS_SCENE_WIRE_OBJECT_SIZE)

typedef enum {
    QCOS_SCENE_OK = 0,
    QCOS_SCENE_INVALID = 1,
    QCOS_SCENE_RANGE = 2,
    QCOS_SCENE_CAPACITY = 3,
    QCOS_SCENE_DUPLICATE_ID = 4,
    QCOS_SCENE_NOT_FOUND = 5,
    QCOS_SCENE_BUFFER_TOO_SMALL = 6
} qcos_scene_status_t;

typedef enum {
    QCOS_SCENE_RECT = 1,
    QCOS_SCENE_CIRCLE = 2,
    QCOS_SCENE_LINE = 3,
    QCOS_SCENE_ARROW = 4
} qcos_scene_primitive_t;

typedef struct {
    uint32_t id;
    qcos_scene_primitive_t primitive;
    /* Frame indices are inclusive and must fall inside [0, frame_count). */
    uint32_t first_frame;
    uint32_t last_frame;
    /*
     * Rect/circle: coordinates animate the top-left/center position.
     * Line/arrow: coordinates are the fixed start and end points; timing
     * reveals the line toward the end point. Extents are canvas units.
     */
    int32_t x_from;
    int32_t y_from;
    int32_t x_to;
    int32_t y_to;
    /*
     * Rect: width/height; circle: radius in extent_x; line/arrow:
     * stroke width in extent_x. extent_y is zero for circles and strokes.
     */
    int32_t extent_x;
    int32_t extent_y;
    uint32_t rgba;
} qcos_scene_object_t;

typedef struct {
    uint32_t width;
    uint32_t height;
    uint32_t fps;
    uint32_t duration_ms;
    uint32_t frame_count;
    uint32_t object_count;
    qcos_scene_object_t objects[QCOS_SCENE_MAX_OBJECTS];
} qcos_scene_t;

typedef struct {
    int32_t x;
    int32_t y;
} qcos_scene_position_t;

qcos_scene_status_t qcos_scene_init(qcos_scene_t *scene,
                                    uint32_t width,
                                    uint32_t height,
                                    uint32_t fps,
                                    uint32_t duration_ms);

qcos_scene_status_t qcos_scene_add(qcos_scene_t *scene,
                                   const qcos_scene_object_t *object);

qcos_scene_status_t qcos_scene_validate(const qcos_scene_t *scene);

/* Validate once before a frame loop; sampling checks only the selected object. */
qcos_scene_status_t qcos_scene_sample(const qcos_scene_t *scene,
                                      uint32_t object_id,
                                      uint32_t frame,
                                      qcos_scene_position_t *position);

/*
 * Wire v1: "QCS1", six little-endian u32 header fields, then object_count
 * fixed records of eleven little-endian u32 fields. `scene`, `output`, and
 * `written` must refer to non-overlapping storage. The output buffer is
 * unchanged on invalid input or insufficient capacity.
 */
qcos_scene_status_t qcos_scene_encode_wire(const qcos_scene_t *scene,
                                           uint8_t *output,
                                           uint32_t output_capacity,
                                           uint32_t *written);

#ifdef __cplusplus
}
#endif

#endif
