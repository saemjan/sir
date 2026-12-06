#include "scene.h"

#include <errno.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define VIDEO_WIDTH 320u
#define VIDEO_HEIGHT 180u
#define VIDEO_FPS 24u
#define VIDEO_DURATION_MS 2000u
#define AUDIO_SAMPLE_RATE 48000u
#define AUDIO_SAMPLES_PER_FRAME (AUDIO_SAMPLE_RATE / VIDEO_FPS)
#define VIDEO_ROW_BYTES (((VIDEO_WIDTH * 3u) + 3u) & ~3u)
#define VIDEO_FRAME_BYTES (VIDEO_ROW_BYTES * VIDEO_HEIGHT)
#define AUDIO_FRAME_BYTES (AUDIO_SAMPLES_PER_FRAME * 2u)
#define MEDIA_CHUNK_COUNT (2u * ((VIDEO_DURATION_MS * VIDEO_FPS + 999u) / 1000u))
#define AUDIO_AMPLITUDE 12000

typedef struct {
    char tag[4];
    uint32_t flags;
    uint32_t offset;
    uint32_t size;
} avi_index_entry_t;

static int write_bytes(FILE *file, const void *data, size_t size)
{
    return fwrite(data, 1u, size, file) == size;
}

static int write_u16(FILE *file, uint16_t value)
{
    const uint8_t bytes[2] = {
        (uint8_t)(value & UINT16_C(0xff)),
        (uint8_t)((value >> 8) & UINT16_C(0xff))
    };
    return write_bytes(file, bytes, sizeof(bytes));
}

static int write_u32(FILE *file, uint32_t value)
{
    const uint8_t bytes[4] = {
        (uint8_t)(value & UINT32_C(0xff)),
        (uint8_t)((value >> 8) & UINT32_C(0xff)),
        (uint8_t)((value >> 16) & UINT32_C(0xff)),
        (uint8_t)((value >> 24) & UINT32_C(0xff))
    };
    return write_bytes(file, bytes, sizeof(bytes));
}

static int write_fourcc(FILE *file, const char tag[4])
{
    return write_bytes(file, tag, 4u);
}

static int begin_chunk(FILE *file, const char tag[4], long *size_position)
{
    if (!write_fourcc(file, tag)) {
        return 0;
    }
    *size_position = ftell(file);
    return *size_position >= 0 && write_u32(file, 0u);
}

static int end_chunk(FILE *file, long size_position, uint32_t *chunk_size)
{
    const long end_position = ftell(file);
    const long data_position = size_position + 4L;
    long padded_end;
    long size;

    if (end_position < data_position) {
        return 0;
    }
    size = end_position - data_position;
    if ((uintmax_t)size > UINT32_MAX) {
        return 0;
    }
    padded_end = end_position;
    if ((size & 1L) != 0L) {
        const uint8_t padding = 0u;
        if (!write_bytes(file, &padding, sizeof(padding))) {
            return 0;
        }
        ++padded_end;
    }
    if (fseek(file, size_position, SEEK_SET) != 0 ||
        !write_u32(file, (uint32_t)size) ||
        fseek(file, padded_end, SEEK_SET) != 0) {
        return 0;
    }
    if (chunk_size != NULL) {
        *chunk_size = (uint32_t)size;
    }
    return 1;
}

static int begin_list(FILE *file, const char list_type[4], long *size_position)
{
    return begin_chunk(file, "LIST", size_position) &&
           write_fourcc(file, list_type);
}

static int write_main_header(FILE *file, uint32_t frame_count)
{
    const uint64_t max_bytes_per_second =
        (uint64_t)VIDEO_FRAME_BYTES * VIDEO_FPS +
        (uint64_t)AUDIO_SAMPLE_RATE * 2u;
    const uint32_t microseconds_per_frame = 1000000u / VIDEO_FPS;
    const uint32_t suggested_buffer =
        VIDEO_FRAME_BYTES > AUDIO_FRAME_BYTES
            ? VIDEO_FRAME_BYTES
            : AUDIO_FRAME_BYTES;

    return write_u32(file, microseconds_per_frame) &&
           write_u32(file, (uint32_t)max_bytes_per_second) &&
           write_u32(file, 0u) &&
           write_u32(file, UINT32_C(0x110)) &&
           write_u32(file, frame_count) &&
           write_u32(file, 0u) &&
           write_u32(file, 2u) &&
           write_u32(file, suggested_buffer) &&
           write_u32(file, VIDEO_WIDTH) &&
           write_u32(file, VIDEO_HEIGHT) &&
           write_u32(file, 0u) &&
           write_u32(file, 0u) &&
           write_u32(file, 0u) &&
           write_u32(file, 0u);
}

static int write_stream_header(FILE *file,
                               const char type[4],
                               const char handler[4],
                               uint32_t scale,
                               uint32_t rate,
                               uint32_t length,
                               uint32_t suggested_buffer,
                               uint32_t sample_size)
{
    const int is_video = memcmp(type, "vids", 4u) == 0;

    return write_fourcc(file, type) &&
           write_fourcc(file, handler) &&
           write_u32(file, 0u) &&
           write_u16(file, 0u) &&
           write_u16(file, 0u) &&
           write_u32(file, 0u) &&
           write_u32(file, scale) &&
           write_u32(file, rate) &&
           write_u32(file, 0u) &&
           write_u32(file, length) &&
           write_u32(file, suggested_buffer) &&
           write_u32(file, 0u) &&
           write_u32(file, sample_size) &&
           write_u16(file, 0u) &&
           write_u16(file, 0u) &&
           write_u16(file, is_video ? (uint16_t)VIDEO_WIDTH : 0u) &&
           write_u16(file, is_video ? (uint16_t)VIDEO_HEIGHT : 0u);
}

static int write_video_stream(FILE *file, uint32_t frame_count)
{
    long list_size_position;
    long chunk_size_position;
    int ok;

    if (!begin_list(file, "strl", &list_size_position) ||
        !begin_chunk(file, "strh", &chunk_size_position) ||
        !write_stream_header(file, "vids", "DIB ", 1u, VIDEO_FPS,
                             frame_count, VIDEO_FRAME_BYTES, 0u) ||
        !end_chunk(file, chunk_size_position, NULL) ||
        !begin_chunk(file, "strf", &chunk_size_position) ||
        !write_u32(file, 40u) ||
        !write_u32(file, VIDEO_WIDTH) ||
        !write_u32(file, VIDEO_HEIGHT) ||
        !write_u16(file, 1u) ||
        !write_u16(file, 24u) ||
        !write_u32(file, 0u) ||
        !write_u32(file, VIDEO_FRAME_BYTES) ||
        !write_u32(file, 0u) ||
        !write_u32(file, 0u) ||
        !write_u32(file, 0u) ||
        !write_u32(file, 0u) ||
        !end_chunk(file, chunk_size_position, NULL)) {
        return 0;
    }
    ok = end_chunk(file, list_size_position, NULL);
    return ok;
}

static int write_audio_stream(FILE *file, uint32_t sample_count)
{
    long list_size_position;
    long chunk_size_position;

    if (!begin_list(file, "strl", &list_size_position) ||
        !begin_chunk(file, "strh", &chunk_size_position) ||
        !write_stream_header(file, "auds", "\0\0\0\0", 2u,
                             AUDIO_SAMPLE_RATE * 2u, sample_count,
                             AUDIO_FRAME_BYTES, 2u) ||
        !end_chunk(file, chunk_size_position, NULL) ||
        !begin_chunk(file, "strf", &chunk_size_position) ||
        !write_u16(file, 1u) ||
        !write_u16(file, 1u) ||
        !write_u32(file, AUDIO_SAMPLE_RATE) ||
        !write_u32(file, AUDIO_SAMPLE_RATE * 2u) ||
        !write_u16(file, 2u) ||
        !write_u16(file, 16u) ||
        !end_chunk(file, chunk_size_position, NULL)) {
        return 0;
    }
    return end_chunk(file, list_size_position, NULL);
}

static int write_headers(FILE *file, uint32_t frame_count)
{
    long header_list_size_position;
    long main_header_size_position;

    if (!begin_list(file, "hdrl", &header_list_size_position) ||
        !begin_chunk(file, "avih", &main_header_size_position) ||
        !write_main_header(file, frame_count) ||
        !end_chunk(file, main_header_size_position, NULL) ||
        !write_video_stream(file, frame_count) ||
        !write_audio_stream(file, frame_count * AUDIO_SAMPLES_PER_FRAME)) {
        return 0;
    }
    return end_chunk(file, header_list_size_position, NULL);
}

static uint32_t to_pixel(int32_t coordinate, uint32_t dimension)
{
    return (uint32_t)(((uint64_t)(uint32_t)coordinate * dimension) /
                      QCOS_SCENE_COORD_MAX);
}

static void fill_background(uint8_t *frame)
{
    uint32_t y;
    const uint8_t background[3] = {35u, 24u, 18u};

    for (y = 0u; y < VIDEO_HEIGHT; ++y) {
        uint32_t x;
        for (x = 0u; x < VIDEO_WIDTH; ++x) {
            const size_t offset =
                (size_t)(VIDEO_HEIGHT - 1u - y) * VIDEO_ROW_BYTES + x * 3u;
            (void)memcpy(frame + offset, background, sizeof(background));
        }
    }
}

static int draw_object(uint8_t *frame,
                       const qcos_scene_t *scene,
                       const qcos_scene_object_t *object,
                       uint32_t frame_number)
{
    qcos_scene_position_t position;
    uint32_t y;
    uint8_t blue;
    uint8_t green;
    uint8_t red;

    if (qcos_scene_sample(scene, object->id, frame_number, &position) !=
        QCOS_SCENE_OK) {
        return 0;
    }
    red = (uint8_t)(object->rgba >> 24);
    green = (uint8_t)(object->rgba >> 16);
    blue = (uint8_t)(object->rgba >> 8);

    if (object->primitive == QCOS_SCENE_RECT) {
        const uint32_t x0 = to_pixel(position.x, VIDEO_WIDTH);
        const uint32_t y0 = to_pixel(position.y, VIDEO_HEIGHT);
        const uint32_t x1 = to_pixel(position.x + object->extent_x,
                                     VIDEO_WIDTH);
        const uint32_t y1 = to_pixel(position.y + object->extent_y,
                                     VIDEO_HEIGHT);
        for (y = y0; y < y1 && y < VIDEO_HEIGHT; ++y) {
            uint32_t x;
            for (x = x0; x < x1 && x < VIDEO_WIDTH; ++x) {
                const size_t offset =
                    (size_t)(VIDEO_HEIGHT - 1u - y) * VIDEO_ROW_BYTES + x * 3u;
                frame[offset] = blue;
                frame[offset + 1u] = green;
                frame[offset + 2u] = red;
            }
        }
    } else {
        const int64_t radius = object->extent_x;
        const int64_t radius_squared = radius * radius;
        for (y = 0u; y < VIDEO_HEIGHT; ++y) {
            uint32_t x;
            const int64_t canvas_y =
                (int64_t)(((uint64_t)(2u * y + 1u) *
                           QCOS_SCENE_COORD_MAX) /
                          (2u * VIDEO_HEIGHT));
            const int64_t dy = canvas_y - position.y;
            for (x = 0u; x < VIDEO_WIDTH; ++x) {
                const int64_t canvas_x =
                    (int64_t)(((uint64_t)(2u * x + 1u) *
                               QCOS_SCENE_COORD_MAX) /
                              (2u * VIDEO_WIDTH));
                const int64_t dx = canvas_x - position.x;
                if (dx * dx + dy * dy <= radius_squared) {
                    const size_t offset =
                        (size_t)(VIDEO_HEIGHT - 1u - y) * VIDEO_ROW_BYTES +
                        x * 3u;
                    frame[offset] = blue;
                    frame[offset + 1u] = green;
                    frame[offset + 2u] = red;
                }
            }
        }
    }
    return 1;
}

static int create_scene(qcos_scene_t *scene)
{
    qcos_scene_object_t object;

    if (qcos_scene_init(scene, VIDEO_WIDTH, VIDEO_HEIGHT, VIDEO_FPS,
                        VIDEO_DURATION_MS) != QCOS_SCENE_OK) {
        return 0;
    }
    (void)memset(&object, 0, sizeof(object));
    object.id = 1u;
    object.primitive = QCOS_SCENE_RECT;
    object.first_frame = 0u;
    object.last_frame = scene->frame_count - 1u;
    object.x_from = 50000;
    object.y_from = 430000;
    object.x_to = 800000;
    object.y_to = 430000;
    object.extent_x = 130000;
    object.extent_y = 120000;
    object.rgba = UINT32_C(0x45c4f2ff);
    if (qcos_scene_add(scene, &object) != QCOS_SCENE_OK) {
        return 0;
    }

    object.id = 2u;
    object.primitive = QCOS_SCENE_CIRCLE;
    object.x_from = 180000;
    object.y_from = 220000;
    object.x_to = 820000;
    object.y_to = 220000;
    object.extent_x = 70000;
    object.extent_y = 0;
    object.rgba = UINT32_C(0xf2bd45ff);
    return qcos_scene_add(scene, &object) == QCOS_SCENE_OK &&
           qcos_scene_validate(scene) == QCOS_SCENE_OK;
}

static int write_video_frame(FILE *file,
                             const uint8_t *frame,
                             long movi_type_position,
                             avi_index_entry_t *entry)
{
    long size_position;
    const long chunk_position = ftell(file);

    if (chunk_position < 0 ||
        !begin_chunk(file, "00db", &size_position) ||
        !write_bytes(file, frame, VIDEO_FRAME_BYTES) ||
        !end_chunk(file, size_position, &entry->size)) {
        return 0;
    }
    if ((uintmax_t)(chunk_position - movi_type_position) > UINT32_MAX) {
        return 0;
    }
    (void)memcpy(entry->tag, "00db", 4u);
    entry->flags = UINT32_C(0x10);
    entry->offset = (uint32_t)(chunk_position - movi_type_position);
    return 1;
}

static int write_audio_frame(FILE *file,
                             const uint8_t *audio,
                             long movi_type_position,
                             avi_index_entry_t *entry)
{
    long size_position;
    const long chunk_position = ftell(file);

    if (chunk_position < 0 ||
        !begin_chunk(file, "01wb", &size_position) ||
        !write_bytes(file, audio, AUDIO_FRAME_BYTES) ||
        !end_chunk(file, size_position, &entry->size)) {
        return 0;
    }
    if ((uintmax_t)(chunk_position - movi_type_position) > UINT32_MAX) {
        return 0;
    }
    (void)memcpy(entry->tag, "01wb", 4u);
    entry->flags = 0u;
    entry->offset = (uint32_t)(chunk_position - movi_type_position);
    return 1;
}

static void make_audio(uint8_t *audio, uint32_t *phase)
{
    const uint32_t phase_increment =
        (uint32_t)(((uint64_t)440u << 32) / AUDIO_SAMPLE_RATE);
    uint32_t sample_number;

    for (sample_number = 0u; sample_number < AUDIO_SAMPLES_PER_FRAME;
         ++sample_number) {
        int32_t sample;
        const uint64_t half_phase = *phase & UINT32_C(0x7fffffff);
        const int32_t ramp =
            (int32_t)((half_phase * (2u * AUDIO_AMPLITUDE)) >> 31);

        sample = (*phase & UINT32_C(0x80000000)) == 0u
                     ? -AUDIO_AMPLITUDE + ramp
                     : AUDIO_AMPLITUDE - ramp;
        *phase += phase_increment;
        audio[sample_number * 2u] = (uint8_t)(sample & 0xff);
        audio[sample_number * 2u + 1u] =
            (uint8_t)(((uint32_t)sample >> 8) & 0xffu);
    }
}

static int write_index(FILE *file,
                       const avi_index_entry_t *entries,
                       uint32_t entry_count)
{
    long size_position;
    uint32_t i;

    if (!begin_chunk(file, "idx1", &size_position)) {
        return 0;
    }
    for (i = 0u; i < entry_count; ++i) {
        if (!write_fourcc(file, entries[i].tag) ||
            !write_u32(file, entries[i].flags) ||
            !write_u32(file, entries[i].offset) ||
            !write_u32(file, entries[i].size)) {
            return 0;
        }
    }
    return end_chunk(file, size_position, NULL);
}

static int write_avi(FILE *file, const qcos_scene_t *scene)
{
    uint8_t frame[VIDEO_FRAME_BYTES];
    uint8_t audio[AUDIO_FRAME_BYTES];
    avi_index_entry_t entries[MEDIA_CHUNK_COUNT];
    long riff_size_position;
    long movi_size_position;
    long movi_type_position;
    uint32_t entry_count = 0u;
    uint32_t phase = 0u;
    uint32_t frame_number;

    if (!begin_chunk(file, "RIFF", &riff_size_position) ||
        !write_fourcc(file, "AVI ") ||
        !write_headers(file, scene->frame_count) ||
        !begin_list(file, "movi", &movi_size_position)) {
        return 0;
    }
    movi_type_position = ftell(file) - 4L;
    if (movi_type_position < 0) {
        return 0;
    }
    for (frame_number = 0u; frame_number < scene->frame_count; ++frame_number) {
        uint32_t object_number;

        fill_background(frame);
        for (object_number = 0u; object_number < scene->object_count;
             ++object_number) {
            if (!draw_object(frame, scene, &scene->objects[object_number],
                             frame_number)) {
                return 0;
            }
        }
        if (entry_count >= MEDIA_CHUNK_COUNT ||
            !write_video_frame(file, frame, movi_type_position,
                               &entries[entry_count++])) {
            return 0;
        }
        make_audio(audio, &phase);
        if (entry_count >= MEDIA_CHUNK_COUNT ||
            !write_audio_frame(file, audio, movi_type_position,
                               &entries[entry_count++])) {
            return 0;
        }
    }
    return end_chunk(file, movi_size_position, NULL) &&
           write_index(file, entries, entry_count) &&
           end_chunk(file, riff_size_position, NULL);
}

int main(int argc, char **argv)
{
    const char *output_path = argc == 2 ? argv[1] : "build/qcos-demo.avi";
    qcos_scene_t scene;
    FILE *file;

    if (argc > 2 || !create_scene(&scene)) {
        (void)fprintf(stderr, "usage: %s [output.avi]\n", argv[0]);
        return 2;
    }
    file = fopen(output_path, "wb");
    if (file == NULL) {
        (void)fprintf(stderr, "cannot open %s: %s\n", output_path,
                      strerror(errno));
        return 1;
    }
    if (!write_avi(file, &scene)) {
        const int saved_errno = errno;
        (void)fclose(file);
        (void)fprintf(stderr, "failed writing %s: %s\n", output_path,
                      strerror(saved_errno));
        return 1;
    }
    if (fclose(file) != 0) {
        (void)fprintf(stderr, "failed closing %s: %s\n", output_path,
                      strerror(errno));
        return 1;
    }
    (void)printf("wrote %s: %ux%u, %u fps, %u frames, PCM audio\n",
                 output_path, VIDEO_WIDTH, VIDEO_HEIGHT, VIDEO_FPS,
                 scene.frame_count);
    return 0;
}
