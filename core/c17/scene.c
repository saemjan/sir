#include "scene.h"

#include <limits.h>
#include <stddef.h>
#include <string.h>

static int coordinate_valid(int32_t value)
{
    return value >= 0 && value <= QCOS_SCENE_COORD_MAX;
}

static int object_valid(const qcos_scene_t *scene,
                        const qcos_scene_object_t *object)
{
    if (scene == NULL || object == NULL || object->id == 0u) {
        return 0;
    }
    if (object->primitive != QCOS_SCENE_RECT &&
        object->primitive != QCOS_SCENE_CIRCLE &&
        object->primitive != QCOS_SCENE_LINE &&
        object->primitive != QCOS_SCENE_ARROW) {
        return 0;
    }
    if (object->first_frame > object->last_frame ||
        object->last_frame >= scene->frame_count ||
        ((object->primitive == QCOS_SCENE_RECT ||
          object->primitive == QCOS_SCENE_CIRCLE) &&
         object->first_frame == object->last_frame &&
         (object->x_from != object->x_to || object->y_from != object->y_to))) {
        return 0;
    }
    if (!coordinate_valid(object->x_from) ||
        !coordinate_valid(object->y_from) ||
        !coordinate_valid(object->x_to) ||
        !coordinate_valid(object->y_to) ||
        !coordinate_valid(object->extent_x) ||
        !coordinate_valid(object->extent_y)) {
        return 0;
    }
    if (object->primitive == QCOS_SCENE_RECT &&
        (object->extent_x == 0 || object->extent_y == 0)) {
        return 0;
    }
    if (object->primitive == QCOS_SCENE_CIRCLE &&
        (object->extent_x == 0 || object->extent_y != 0)) {
        return 0;
    }
    if ((object->primitive == QCOS_SCENE_LINE ||
         object->primitive == QCOS_SCENE_ARROW) &&
        (object->extent_x == 0 ||
         object->extent_x > QCOS_SCENE_MAX_STROKE ||
         object->extent_y != 0 ||
         (object->primitive == QCOS_SCENE_ARROW &&
          object->x_from == object->x_to &&
          object->y_from == object->y_to))) {
        return 0;
    }
    if (object->primitive == QCOS_SCENE_RECT) {
        if ((int64_t)object->x_from + object->extent_x >
                QCOS_SCENE_COORD_MAX ||
            (int64_t)object->y_from + object->extent_y >
                QCOS_SCENE_COORD_MAX ||
            (int64_t)object->x_to + object->extent_x >
                QCOS_SCENE_COORD_MAX ||
            (int64_t)object->y_to + object->extent_y >
                QCOS_SCENE_COORD_MAX) {
            return 0;
        }
    } else if (object->primitive == QCOS_SCENE_CIRCLE &&
               (object->x_from < object->extent_x ||
               object->y_from < object->extent_x ||
               object->x_to < object->extent_x ||
               object->y_to < object->extent_x ||
               (int64_t)object->x_from + object->extent_x >
                   QCOS_SCENE_COORD_MAX ||
               (int64_t)object->y_from + object->extent_x >
                   QCOS_SCENE_COORD_MAX ||
               (int64_t)object->x_to + object->extent_x >
                   QCOS_SCENE_COORD_MAX ||
               (int64_t)object->y_to + object->extent_x >
                   QCOS_SCENE_COORD_MAX)) {
        return 0;
    }
    return 1;
}

static int scene_header_valid(const qcos_scene_t *scene)
{
    uint64_t expected_frames;

    if (scene == NULL || scene->width == 0u ||
        scene->width > QCOS_SCENE_MAX_DIMENSION ||
        scene->height == 0u ||
        scene->height > QCOS_SCENE_MAX_DIMENSION ||
        scene->fps == 0u || scene->fps > QCOS_SCENE_MAX_FPS ||
        scene->duration_ms == 0u ||
        scene->duration_ms > QCOS_SCENE_MAX_DURATION_MS) {
        return 0;
    }
    expected_frames =
        ((uint64_t)scene->duration_ms * scene->fps + 999u) / 1000u;
    return scene->frame_count == expected_frames;
}

qcos_scene_status_t qcos_scene_init(qcos_scene_t *scene,
                                    uint32_t width,
                                    uint32_t height,
                                    uint32_t fps,
                                    uint32_t duration_ms)
{
    uint64_t frame_numerator;
    uint64_t frame_count;

    if (scene == NULL) {
        return QCOS_SCENE_INVALID;
    }
    if (width == 0u || width > QCOS_SCENE_MAX_DIMENSION ||
        height == 0u || height > QCOS_SCENE_MAX_DIMENSION ||
        fps == 0u || fps > QCOS_SCENE_MAX_FPS ||
        duration_ms == 0u || duration_ms > QCOS_SCENE_MAX_DURATION_MS) {
        return QCOS_SCENE_RANGE;
    }

    frame_numerator = (uint64_t)duration_ms * (uint64_t)fps;
    frame_count = (frame_numerator + 999u) / 1000u;
    if (frame_count == 0u || frame_count > UINT32_MAX) {
        return QCOS_SCENE_RANGE;
    }

    (void)memset(scene, 0, sizeof(*scene));
    scene->width = width;
    scene->height = height;
    scene->fps = fps;
    scene->duration_ms = duration_ms;
    scene->frame_count = (uint32_t)frame_count;
    return QCOS_SCENE_OK;
}

qcos_scene_status_t qcos_scene_add(qcos_scene_t *scene,
                                   const qcos_scene_object_t *object)
{
    uint32_t i;

    if (!scene_header_valid(scene) || object == NULL ||
        scene->object_count > QCOS_SCENE_MAX_OBJECTS) {
        return QCOS_SCENE_INVALID;
    }
    if (!object_valid(scene, object)) {
        return QCOS_SCENE_RANGE;
    }
    for (i = 0u; i < scene->object_count; ++i) {
        if (scene->objects[i].id == object->id) {
            return QCOS_SCENE_DUPLICATE_ID;
        }
    }
    if (scene->object_count == QCOS_SCENE_MAX_OBJECTS) {
        return QCOS_SCENE_CAPACITY;
    }

    scene->objects[scene->object_count] = *object;
    ++scene->object_count;
    return QCOS_SCENE_OK;
}

qcos_scene_status_t qcos_scene_validate(const qcos_scene_t *scene)
{
    uint32_t i;

    if (!scene_header_valid(scene) ||
        scene->object_count > QCOS_SCENE_MAX_OBJECTS) {
        return QCOS_SCENE_INVALID;
    }
    for (i = 0u; i < scene->object_count; ++i) {
        uint32_t j;
        if (!object_valid(scene, &scene->objects[i])) {
            return QCOS_SCENE_RANGE;
        }
        for (j = 0u; j < i; ++j) {
            if (scene->objects[i].id == scene->objects[j].id) {
                return QCOS_SCENE_DUPLICATE_ID;
            }
        }
    }
    return QCOS_SCENE_OK;
}

qcos_scene_status_t qcos_scene_sample(const qcos_scene_t *scene,
                                      uint32_t object_id,
                                      uint32_t frame,
                                      qcos_scene_position_t *position)
{
    uint32_t i;
    const qcos_scene_object_t *object = NULL;

    if (position == NULL) {
        return QCOS_SCENE_INVALID;
    }
    if (!scene_header_valid(scene) ||
        scene->object_count > QCOS_SCENE_MAX_OBJECTS) {
        return QCOS_SCENE_INVALID;
    }
    if (frame >= scene->frame_count) {
        return QCOS_SCENE_RANGE;
    }
    for (i = 0u; i < scene->object_count; ++i) {
        if (scene->objects[i].id == object_id) {
            if (object != NULL) {
                return QCOS_SCENE_DUPLICATE_ID;
            }
            object = &scene->objects[i];
        }
    }
    if (object == NULL) {
        return QCOS_SCENE_NOT_FOUND;
    }
    if (!object_valid(scene, object)) {
        return QCOS_SCENE_RANGE;
    }

    if ((object->primitive == QCOS_SCENE_LINE ||
         object->primitive == QCOS_SCENE_ARROW) &&
        object->first_frame == object->last_frame) {
        position->x = object->x_to;
        position->y = object->y_to;
    } else if (frame <= object->first_frame) {
        position->x = object->x_from;
        position->y = object->y_from;
    } else if (frame >= object->last_frame) {
        position->x = object->x_to;
        position->y = object->y_to;
    } else {
        const int64_t elapsed = (int64_t)(frame - object->first_frame);
        const int64_t duration =
            (int64_t)(object->last_frame - object->first_frame);
        const int64_t dx = (int64_t)object->x_to - object->x_from;
        const int64_t dy = (int64_t)object->y_to - object->y_from;
        position->x = object->x_from + (int32_t)((dx * elapsed) / duration);
        position->y = object->y_from + (int32_t)((dy * elapsed) / duration);
    }
    return QCOS_SCENE_OK;
}

static void write_u32_le(uint8_t *output, uint32_t value)
{
    output[0] = (uint8_t)(value & UINT32_C(0xff));
    output[1] = (uint8_t)((value >> 8) & UINT32_C(0xff));
    output[2] = (uint8_t)((value >> 16) & UINT32_C(0xff));
    output[3] = (uint8_t)((value >> 24) & UINT32_C(0xff));
}

qcos_scene_status_t qcos_scene_encode_wire(const qcos_scene_t *scene,
                                           uint8_t *output,
                                           uint32_t output_capacity,
                                           uint32_t *written)
{
    qcos_scene_status_t validation;
    uint32_t required;
    uint32_t offset;
    uint32_t i;

    if (written == NULL) {
        return QCOS_SCENE_INVALID;
    }
    *written = 0u;
    if (output == NULL) {
        return QCOS_SCENE_INVALID;
    }
    validation = qcos_scene_validate(scene);
    if (validation != QCOS_SCENE_OK) {
        return validation;
    }

    required = QCOS_SCENE_WIRE_HEADER_SIZE +
               scene->object_count * QCOS_SCENE_WIRE_OBJECT_SIZE;
    if (output_capacity < required) {
        *written = required;
        return QCOS_SCENE_BUFFER_TOO_SMALL;
    }

    output[0] = (uint8_t)'Q';
    output[1] = (uint8_t)'C';
    output[2] = (uint8_t)'S';
    output[3] = (uint8_t)'1';
    write_u32_le(output + 4u, scene->width);
    write_u32_le(output + 8u, scene->height);
    write_u32_le(output + 12u, scene->fps);
    write_u32_le(output + 16u, scene->duration_ms);
    write_u32_le(output + 20u, scene->frame_count);
    write_u32_le(output + 24u, scene->object_count);

    offset = QCOS_SCENE_WIRE_HEADER_SIZE;
    for (i = 0u; i < scene->object_count; ++i) {
        const qcos_scene_object_t *object = &scene->objects[i];
        write_u32_le(output + offset, object->id);
        write_u32_le(output + offset + 4u, (uint32_t)object->primitive);
        write_u32_le(output + offset + 8u, object->first_frame);
        write_u32_le(output + offset + 12u, object->last_frame);
        write_u32_le(output + offset + 16u, (uint32_t)object->x_from);
        write_u32_le(output + offset + 20u, (uint32_t)object->y_from);
        write_u32_le(output + offset + 24u, (uint32_t)object->x_to);
        write_u32_le(output + offset + 28u, (uint32_t)object->y_to);
        write_u32_le(output + offset + 32u, (uint32_t)object->extent_x);
        write_u32_le(output + offset + 36u, (uint32_t)object->extent_y);
        write_u32_le(output + offset + 40u, object->rgba);
        offset += QCOS_SCENE_WIRE_OBJECT_SIZE;
    }

    *written = required;
    return QCOS_SCENE_OK;
}
