#include "scene.h"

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

static qcos_scene_object_t rectangle(uint32_t id)
{
    qcos_scene_object_t object;
    (void)memset(&object, 0, sizeof(object));
    object.id = id;
    object.primitive = QCOS_SCENE_RECT;
    object.first_frame = 0u;
    object.last_frame = 60u;
    object.x_from = 0;
    object.y_from = 100000;
    object.x_to = 500000;
    object.y_to = 300000;
    object.extent_x = 200000;
    object.extent_y = 100000;
    object.rgba = UINT32_C(0x63d2b4ff);
    return object;
}

int main(void)
{
    qcos_scene_t scene;
    qcos_scene_object_t object;
    qcos_scene_position_t position;
    uint8_t wire[QCOS_SCENE_WIRE_MAX_SIZE];
    uint8_t repeated[QCOS_SCENE_WIRE_MAX_SIZE];
    uint8_t short_buffer[QCOS_SCENE_WIRE_HEADER_SIZE +
                         QCOS_SCENE_WIRE_OBJECT_SIZE];
    static const uint8_t expected_header[QCOS_SCENE_WIRE_HEADER_SIZE] = {
        'Q', 'C', 'S', '1',
        0x80u, 0x07u, 0u, 0u, 0x38u, 0x04u, 0u, 0u,
        30u, 0u, 0u, 0u, 0x98u, 0x08u, 0u, 0u,
        66u, 0u, 0u, 0u, 1u, 0u, 0u, 0u
    };
    static const uint8_t expected_object[QCOS_SCENE_WIRE_OBJECT_SIZE] = {
        1u, 0u, 0u, 0u,
        1u, 0u, 0u, 0u,
        0u, 0u, 0u, 0u,
        60u, 0u, 0u, 0u,
        0u, 0u, 0u, 0u,
        0xa0u, 0x86u, 0x01u, 0u,
        0x20u, 0xa1u, 0x07u, 0u,
        0xe0u, 0x93u, 0x04u, 0u,
        0x40u, 0x0du, 0x03u, 0u,
        0xa0u, 0x86u, 0x01u, 0u,
        0xffu, 0xb4u, 0xd2u, 0x63u
    };
    uint32_t written;
    uint32_t repeated_written;
    uint32_t i;

    CHECK(qcos_scene_init(&scene, 1920u, 1080u, 30u, 2200u) == QCOS_SCENE_OK);
    CHECK(scene.frame_count == 66u);
    object = rectangle(1u);
    CHECK(qcos_scene_add(&scene, &object) == QCOS_SCENE_OK);
    CHECK(qcos_scene_validate(&scene) == QCOS_SCENE_OK);
    CHECK(qcos_scene_encode_wire(&scene, wire, sizeof(wire), &written) ==
          QCOS_SCENE_OK);
    CHECK(written == QCOS_SCENE_WIRE_HEADER_SIZE +
                         QCOS_SCENE_WIRE_OBJECT_SIZE);
    CHECK(memcmp(wire, expected_header, sizeof(expected_header)) == 0);
    CHECK(memcmp(wire + QCOS_SCENE_WIRE_HEADER_SIZE, expected_object,
                 sizeof(expected_object)) == 0);
    CHECK(qcos_scene_encode_wire(&scene, repeated, sizeof(repeated),
                                 &repeated_written) == QCOS_SCENE_OK);
    CHECK(repeated_written == written);
    CHECK(memcmp(wire, repeated, written) == 0);
    (void)memset(short_buffer, 0xa5, sizeof(short_buffer));
    written = 0u;
    CHECK(qcos_scene_encode_wire(&scene, short_buffer, sizeof(short_buffer) - 1u,
                                 &written) == QCOS_SCENE_BUFFER_TOO_SMALL);
    CHECK(written == sizeof(short_buffer));
    for (i = 0u; i < sizeof(short_buffer); ++i) {
        CHECK(short_buffer[i] == 0xa5u);
    }
    CHECK(qcos_scene_encode_wire(&scene, wire, sizeof(wire), NULL) ==
          QCOS_SCENE_INVALID);
    ++scene.frame_count;
    CHECK(qcos_scene_validate(&scene) == QCOS_SCENE_INVALID);
    CHECK(qcos_scene_sample(&scene, 1u, 0u, &position) ==
          QCOS_SCENE_INVALID);
    --scene.frame_count;

    CHECK(qcos_scene_sample(&scene, 1u, 30u, &position) == QCOS_SCENE_OK);
    CHECK(position.x == 250000);
    CHECK(position.y == 200000);
    CHECK(qcos_scene_sample(&scene, 1u, 59u, &position) == QCOS_SCENE_OK);
    CHECK(position.x == 491666);
    CHECK(position.y == 296666);
    CHECK(qcos_scene_sample(&scene, 1u, 60u, &position) == QCOS_SCENE_OK);
    CHECK(position.x == 500000);
    CHECK(position.y == 300000);
    CHECK(qcos_scene_sample(&scene, 1u, 66u, &position) == QCOS_SCENE_RANGE);
    CHECK(qcos_scene_sample(&scene, 2u, 0u, &position) == QCOS_SCENE_NOT_FOUND);
    scene.objects[0].x_from = -1;
    CHECK(qcos_scene_sample(&scene, 1u, 0u, &position) == QCOS_SCENE_RANGE);
    scene.objects[0].x_from = 0;

    CHECK(qcos_scene_add(&scene, &object) == QCOS_SCENE_DUPLICATE_ID);
    object = rectangle(2u);
    object.extent_x = QCOS_SCENE_COORD_MAX;
    CHECK(qcos_scene_add(&scene, &object) == QCOS_SCENE_RANGE);

    object = rectangle(2u);
    object.primitive = QCOS_SCENE_CIRCLE;
    object.x_from = 100000;
    object.y_from = 100000;
    object.x_to = 100000;
    object.y_to = 100000;
    object.extent_x = 50000;
    object.extent_y = 0;
    CHECK(qcos_scene_add(&scene, &object) == QCOS_SCENE_OK);
    object = rectangle(3u);
    object.primitive = QCOS_SCENE_CIRCLE;
    object.x_from = 10000;
    object.y_from = 100000;
    object.x_to = 10000;
    object.y_to = 100000;
    object.extent_x = 50000;
    object.extent_y = 0;
    CHECK(qcos_scene_add(&scene, &object) == QCOS_SCENE_RANGE);

    object = rectangle(3u);
    CHECK(qcos_scene_add(&scene, &object) == QCOS_SCENE_OK);
    object = rectangle(4u);
    object.primitive = QCOS_SCENE_LINE;
    object.first_frame = 10u;
    object.last_frame = 20u;
    object.x_from = 100000;
    object.y_from = 200000;
    object.x_to = 900000;
    object.y_to = 600000;
    object.extent_x = 2000;
    object.extent_y = 0;
    CHECK(qcos_scene_add(&scene, &object) == QCOS_SCENE_OK);
    CHECK(qcos_scene_sample(&scene, 4u, 10u, &position) == QCOS_SCENE_OK);
    CHECK(position.x == 100000 && position.y == 200000);
    CHECK(qcos_scene_sample(&scene, 4u, 15u, &position) == QCOS_SCENE_OK);
    CHECK(position.x == 500000 && position.y == 400000);
    CHECK(qcos_scene_sample(&scene, 4u, 20u, &position) == QCOS_SCENE_OK);
    CHECK(position.x == 900000 && position.y == 600000);

    object = rectangle(5u);
    object.primitive = QCOS_SCENE_ARROW;
    object.first_frame = 30u;
    object.last_frame = 30u;
    object.x_from = 200000;
    object.y_from = 500000;
    object.x_to = 800000;
    object.y_to = 100000;
    object.extent_x = 3000;
    object.extent_y = 0;
    CHECK(qcos_scene_add(&scene, &object) == QCOS_SCENE_OK);
    CHECK(qcos_scene_sample(&scene, 5u, 30u, &position) == QCOS_SCENE_OK);
    CHECK(position.x == 800000 && position.y == 100000);
    object.id = 6u;
    object.x_to = object.x_from;
    object.y_to = object.y_from;
    CHECK(qcos_scene_add(&scene, &object) == QCOS_SCENE_RANGE);
    object.id = 6u;
    object.x_to = 800000;
    object.y_to = 100000;
    object.extent_x = QCOS_SCENE_MAX_STROKE + 1;
    CHECK(qcos_scene_add(&scene, &object) == QCOS_SCENE_RANGE);

    CHECK(qcos_scene_encode_wire(&scene, wire, sizeof(wire), &written) ==
          QCOS_SCENE_OK);
    CHECK(wire[QCOS_SCENE_WIRE_HEADER_SIZE + 3u * QCOS_SCENE_WIRE_OBJECT_SIZE
               + 4u] == (uint8_t)QCOS_SCENE_LINE);
    CHECK(wire[QCOS_SCENE_WIRE_HEADER_SIZE + 4u * QCOS_SCENE_WIRE_OBJECT_SIZE
               + 4u] == (uint8_t)QCOS_SCENE_ARROW);

    for (i = 6u; i <= QCOS_SCENE_MAX_OBJECTS; ++i) {
        object = rectangle(i);
        CHECK(qcos_scene_add(&scene, &object) == QCOS_SCENE_OK);
    }
    object = rectangle(QCOS_SCENE_MAX_OBJECTS + 1u);
    CHECK(qcos_scene_add(&scene, &object) == QCOS_SCENE_CAPACITY);
    CHECK(qcos_scene_validate(&scene) == QCOS_SCENE_OK);
    CHECK(qcos_scene_encode_wire(&scene, wire, sizeof(wire), &written) ==
          QCOS_SCENE_OK);
    CHECK(written == QCOS_SCENE_WIRE_MAX_SIZE);
    (void)memset(repeated, 0x5a, sizeof(repeated));
    scene.objects[QCOS_SCENE_MAX_OBJECTS - 1u].id =
        scene.objects[QCOS_SCENE_MAX_OBJECTS - 2u].id;
    written = 1u;
    CHECK(qcos_scene_sample(&scene, scene.objects[QCOS_SCENE_MAX_OBJECTS - 1u].id,
                            0u, &position) == QCOS_SCENE_DUPLICATE_ID);
    CHECK(qcos_scene_encode_wire(&scene, repeated, sizeof(repeated),
                                 &written) == QCOS_SCENE_DUPLICATE_ID);
    CHECK(written == 0u);
    for (i = 0u; i < sizeof(repeated); ++i) {
        CHECK(repeated[i] == 0x5au);
    }

    CHECK(qcos_scene_init(&scene, 0u, 1080u, 30u, 2000u) == QCOS_SCENE_RANGE);
    CHECK(qcos_scene_init(NULL, 1920u, 1080u, 30u, 2000u) ==
          QCOS_SCENE_INVALID);

    CHECK(qcos_scene_init(&scene, 1u, 1u, 120u, 1u) == QCOS_SCENE_OK);
    object = rectangle(1u);
    object.first_frame = 0u;
    object.last_frame = 0u;
    object.x_to = object.x_from;
    object.y_to = object.y_from;
    object.extent_x = 1;
    object.extent_y = 1;
    CHECK(qcos_scene_add(&scene, &object) == QCOS_SCENE_OK);
    CHECK(qcos_scene_sample(&scene, 1u, 0u, &position) == QCOS_SCENE_OK);
    CHECK(position.x == object.x_from);
    CHECK(position.y == object.y_from);

    (void)puts("C17 scene contract: all checks passed");
    return 0;
}
