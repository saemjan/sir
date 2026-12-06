use qcos_graphic::animation::{sample_keyframes, FrameClock, Keyframe, Point};
use std::collections::HashSet;
use std::env;
use std::fs;
use std::io::{BufWriter, Write};
use std::process;

const WIDTH: usize = 480;
const HEIGHT: usize = 270;
const FPS: u32 = 12;
const DURATION_MS: u32 = 10_000;
const FRAME_COUNT: u32 = 120;
const OBJECT_SIZE: usize = 44;
const HEADER_SIZE: usize = 28;

fn escape_xml(value: &str) -> String {
    let mut escaped = String::new();
    for ch in value.chars() {
        match ch {
            '&' => escaped.push_str("&amp;"),
            '<' => escaped.push_str("&lt;"),
            '>' => escaped.push_str("&gt;"),
            '"' => escaped.push_str("&quot;"),
            '\'' => escaped.push_str("&apos;"),
            _ if (ch as u32) >= 0x20 && (ch as u32) != 0xfffe && (ch as u32) != 0xffff => {
                escaped.push(ch)
            }
            _ => {}
        }
    }
    escaped
}

fn source_map(args: &[String]) -> Result<(), String> {
    let title = escape_xml(&args[1]);
    if title.chars().count() > 160 {
        return Err("source title must not exceed 160 characters".into());
    }
    let pages: Vec<&str> = args[2].split(',').collect();
    if pages.is_empty() || pages.len() > 100 || pages.iter().any(|page| page.is_empty()) {
        return Err("page list must contain 1 to 100 page labels".into());
    }

    let left = 100.0_f64;
    let usable = 1000.0_f64;
    let step = usable / pages.len().max(2) as f64;
    println!(
        r##"<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="560" viewBox="0 0 1200 560">
<rect width="1200" height="560" rx="32" fill="#10182b"/>
<text x="72" y="82" fill="#f3f6ff" font-family="sans-serif" font-size="32">{}</text>
<path d="M 100 300 H 1100" stroke="#7186ad" stroke-width="6" stroke-linecap="round"/>"##,
        title
    );
    for (index, page) in pages.iter().enumerate() {
        let x = left + step * index as f64;
        println!(
            r##"<circle cx="{x:.1}" cy="300" r="28" fill="#63d2b4"/>
<text x="{x:.1}" y="370" text-anchor="middle" fill="#f3f6ff" font-family="sans-serif" font-size="28">source {}</text>"##,
            escape_xml(page)
        );
    }
    println!(
        r##"<text x="72" y="490" fill="#b7c5df" font-family="sans-serif" font-size="22">Source map · verify each claim against its cited location</text>
</svg>"##
    );
    Ok(())
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Primitive {
    Rect,
    Circle,
    Line,
    Arrow,
}

#[derive(Clone, Copy)]
struct SceneObject {
    id: u32,
    primitive: Primitive,
    first_frame: u32,
    last_frame: u32,
    x_from: u32,
    y_from: u32,
    x_to: u32,
    y_to: u32,
    extent_x: u32,
    extent_y: u32,
    color: [u8; 3],
}

fn read_u32(bytes: &[u8], offset: usize) -> Result<u32, String> {
    let value = bytes
        .get(offset..offset + 4)
        .ok_or_else(|| "truncated QCS1 scene".to_string())?;
    Ok(u32::from_le_bytes([value[0], value[1], value[2], value[3]]))
}

fn parse_scene(bytes: &[u8]) -> Result<Vec<SceneObject>, String> {
    if bytes.len() < HEADER_SIZE || &bytes[..4] != b"QCS1" {
        return Err("invalid QCS1 header".into());
    }
    let width = read_u32(bytes, 4)?;
    let height = read_u32(bytes, 8)?;
    let fps = read_u32(bytes, 12)?;
    let duration = read_u32(bytes, 16)?;
    let frame_count = read_u32(bytes, 20)?;
    let count = read_u32(bytes, 24)? as usize;
    if (width, height, fps, duration, frame_count)
        != (WIDTH as u32, HEIGHT as u32, FPS, DURATION_MS, FRAME_COUNT)
        || count > 128
        || bytes.len() != HEADER_SIZE + count * OBJECT_SIZE
    {
        return Err("scene violates the bounded preview contract".into());
    }

    let mut ids = HashSet::new();
    let mut objects = Vec::with_capacity(count);
    for index in 0..count {
        let offset = HEADER_SIZE + index * OBJECT_SIZE;
        let id = read_u32(bytes, offset)?;
        let primitive = read_u32(bytes, offset + 4)?;
        let first = read_u32(bytes, offset + 8)?;
        let last = read_u32(bytes, offset + 12)?;
        let x_from = read_u32(bytes, offset + 16)?;
        let y_from = read_u32(bytes, offset + 20)?;
        let x_to = read_u32(bytes, offset + 24)?;
        let y_to = read_u32(bytes, offset + 28)?;
        let extent_x = read_u32(bytes, offset + 32)?;
        let extent_y = read_u32(bytes, offset + 36)?;
        let rgba = read_u32(bytes, offset + 40)?;
        let shape = match primitive {
            1 => Primitive::Rect,
            2 => Primitive::Circle,
            3 => Primitive::Line,
            4 => Primitive::Arrow,
            _ => return Err(format!("invalid scene object at index {index}")),
        };
        let coordinates_valid = [x_from, y_from, x_to, y_to]
            .iter()
            .all(|coordinate| *coordinate <= 1_000_000);
        let motion_valid = first <= last
            && last < FRAME_COUNT
            && (!matches!(shape, Primitive::Rect | Primitive::Circle)
                || first != last
                || (x_from == x_to && y_from == y_to));
        let geometry_valid = match shape {
            Primitive::Rect => {
                extent_x > 0
                    && extent_y > 0
                    && x_from.saturating_add(extent_x) <= 1_000_000
                    && y_from.saturating_add(extent_y) <= 1_000_000
                    && x_to.saturating_add(extent_x) <= 1_000_000
                    && y_to.saturating_add(extent_y) <= 1_000_000
            }
            Primitive::Circle => {
                extent_x > 0
                    && extent_y == 0
                    && x_from >= extent_x
                    && y_from >= extent_x
                    && x_to >= extent_x
                    && y_to >= extent_x
                    && x_from.saturating_add(extent_x) <= 1_000_000
                    && y_from.saturating_add(extent_x) <= 1_000_000
                    && x_to.saturating_add(extent_x) <= 1_000_000
                    && y_to.saturating_add(extent_x) <= 1_000_000
            }
            Primitive::Line | Primitive::Arrow => {
                extent_x > 0
                    && extent_x <= 10_000
                    && extent_y == 0
                    && (shape != Primitive::Arrow || x_from != x_to || y_from != y_to)
            }
        };
        if id == 0 || !ids.insert(id) || !coordinates_valid || !motion_valid || !geometry_valid {
            return Err(format!("invalid scene object at index {index}"));
        }
        objects.push(SceneObject {
            id,
            primitive: shape,
            first_frame: first,
            last_frame: last,
            x_from,
            y_from,
            x_to,
            y_to,
            extent_x,
            extent_y,
            color: [(rgba >> 24) as u8, (rgba >> 16) as u8, (rgba >> 8) as u8],
        });
    }
    Ok(objects)
}

fn pixel(image: &mut [u8], x: i32, y: i32, color: [u8; 3]) {
    if x < 0 || y < 0 || x >= WIDTH as i32 || y >= HEIGHT as i32 {
        return;
    }
    let offset = (y as usize * WIDTH + x as usize) * 3;
    image[offset..offset + 3].copy_from_slice(&color);
}

fn circle(image: &mut [u8], x: i32, y: i32, radius: i32, color: [u8; 3]) {
    for dy in -radius..=radius {
        for dx in -radius..=radius {
            if dx * dx + dy * dy <= radius * radius {
                pixel(image, x + dx, y + dy, color);
            }
        }
    }
}

fn line(image: &mut [u8], mut x0: i32, mut y0: i32, x1: i32, y1: i32, color: [u8; 3]) {
    let dx = (x1 - x0).abs();
    let sx = if x0 < x1 { 1 } else { -1 };
    let dy = -(y1 - y0).abs();
    let sy = if y0 < y1 { 1 } else { -1 };
    let mut error = dx + dy;
    loop {
        pixel(image, x0, y0, color);
        if x0 == x1 && y0 == y1 {
            break;
        }
        let twice_error = 2 * error;
        if twice_error >= dy {
            error += dy;
            x0 += sx;
        }
        if twice_error <= dx {
            error += dx;
            y0 += sy;
        }
    }
}

fn glyph(character: u8) -> [u8; 7] {
    match character {
        b'A' => [14, 17, 17, 31, 17, 17, 17],
        b'B' => [30, 17, 17, 30, 17, 17, 30],
        b'C' => [14, 17, 16, 16, 16, 17, 14],
        b'D' => [30, 17, 17, 17, 17, 17, 30],
        b'E' => [31, 16, 16, 30, 16, 16, 31],
        b'F' => [31, 16, 16, 30, 16, 16, 16],
        b'G' => [14, 17, 16, 23, 17, 17, 15],
        b'H' => [17, 17, 17, 31, 17, 17, 17],
        b'I' => [14, 4, 4, 4, 4, 4, 14],
        b'J' => [7, 2, 2, 2, 18, 18, 12],
        b'K' => [17, 18, 20, 24, 20, 18, 17],
        b'L' => [16, 16, 16, 16, 16, 16, 31],
        b'M' => [17, 27, 21, 21, 17, 17, 17],
        b'N' => [17, 25, 21, 19, 17, 17, 17],
        b'O' => [14, 17, 17, 17, 17, 17, 14],
        b'P' => [30, 17, 17, 30, 16, 16, 16],
        b'Q' => [14, 17, 17, 17, 21, 18, 13],
        b'R' => [30, 17, 17, 30, 20, 18, 17],
        b'S' => [15, 16, 16, 14, 1, 1, 30],
        b'T' => [31, 4, 4, 4, 4, 4, 4],
        b'U' => [17, 17, 17, 17, 17, 17, 14],
        b'V' => [17, 17, 17, 17, 17, 10, 4],
        b'W' => [17, 17, 17, 21, 21, 21, 10],
        b'X' => [17, 17, 10, 4, 10, 17, 17],
        b'Y' => [17, 17, 10, 4, 4, 4, 4],
        b'Z' => [31, 1, 2, 4, 8, 16, 31],
        b'0' => [14, 17, 19, 21, 25, 17, 14],
        b'1' => [4, 12, 4, 4, 4, 4, 14],
        b'2' => [14, 17, 1, 2, 4, 8, 31],
        b'3' => [30, 1, 1, 14, 1, 1, 30],
        b'4' => [2, 6, 10, 18, 31, 2, 2],
        b'5' => [31, 16, 16, 30, 1, 1, 30],
        b'6' => [14, 16, 16, 30, 17, 17, 14],
        b'7' => [31, 1, 2, 4, 8, 8, 8],
        b'8' => [14, 17, 17, 14, 17, 17, 14],
        b'9' => [14, 17, 17, 15, 1, 1, 14],
        b'=' => [0, 0, 31, 0, 31, 0, 0],
        b'-' => [0, 0, 0, 31, 0, 0, 0],
        b'/' => [1, 2, 2, 4, 8, 8, 16],
        b'.' => [0, 0, 0, 0, 0, 12, 12],
        b':' => [0, 12, 12, 0, 12, 12, 0],
        b'(' => [2, 4, 8, 8, 8, 4, 2],
        b')' => [8, 4, 2, 2, 2, 4, 8],
        b' ' => [0; 7],
        _ => [31, 17, 2, 4, 4, 0, 4],
    }
}

fn text(image: &mut [u8], mut x: i32, y: i32, value: &str, scale: i32, color: [u8; 3]) {
    for character in value.bytes().take(62) {
        for (row, bits) in glyph(character.to_ascii_uppercase()).iter().enumerate() {
            for column in 0..5 {
                if *bits & (1 << (4 - column)) != 0 {
                    for sy in 0..scale {
                        for sx in 0..scale {
                            pixel(
                                image,
                                x + column * scale + sx,
                                y + row as i32 * scale + sy,
                                color,
                            );
                        }
                    }
                }
            }
        }
        x += 6 * scale;
        if x >= WIDTH as i32 {
            break;
        }
    }
}

fn screen_position(x: u32, y: u32) -> (i32, i32) {
    let x = x as usize * WIDTH / 1_000_000;
    let y = y as usize * HEIGHT / 1_000_000;
    (x as i32, y as i32)
}

fn sample_object(object: &SceneObject, frame: u32) -> (u32, u32) {
    if matches!(object.primitive, Primitive::Line | Primitive::Arrow)
        && object.first_frame == object.last_frame
    {
        return (object.x_to, object.y_to);
    }
    if frame <= object.first_frame {
        return (object.x_from, object.y_from);
    }
    if frame >= object.last_frame {
        return (object.x_to, object.y_to);
    }
    let elapsed = i64::from(frame - object.first_frame);
    let duration = i64::from(object.last_frame - object.first_frame);
    let x_delta = i64::from(object.x_to) - i64::from(object.x_from);
    let y_delta = i64::from(object.y_to) - i64::from(object.y_from);
    (
        (i64::from(object.x_from) + x_delta * elapsed / duration) as u32,
        (i64::from(object.y_from) + y_delta * elapsed / duration) as u32,
    )
}

fn stroke_line(
    image: &mut [u8],
    mut x0: i32,
    mut y0: i32,
    x1: i32,
    y1: i32,
    width: i32,
    color: [u8; 3],
) {
    let dx = (x1 - x0).abs();
    let sx = if x0 < x1 { 1 } else { -1 };
    let dy = -(y1 - y0).abs();
    let sy = if y0 < y1 { 1 } else { -1 };
    let mut error = dx + dy;
    let radius = (width.saturating_sub(1) / 2).max(0);
    loop {
        for offset_y in -radius..=radius {
            for offset_x in -radius..=radius {
                pixel(image, x0 + offset_x, y0 + offset_y, color);
            }
        }
        if x0 == x1 && y0 == y1 {
            break;
        }
        let twice_error = 2 * error;
        if twice_error >= dy {
            error += dy;
            x0 += sx;
        }
        if twice_error <= dx {
            error += dx;
            y0 += sy;
        }
    }
}

fn draw_arrow_head(image: &mut [u8], start: (i32, i32), end: (i32, i32), color: [u8; 3]) {
    let dx = f64::from(end.0 - start.0);
    let dy = f64::from(end.1 - start.1);
    let length = (dx * dx + dy * dy).sqrt();
    if length <= f64::EPSILON {
        return;
    }
    let head_length = 9.0_f64.min(length * 0.45);
    let base_x = f64::from(end.0) - dx / length * head_length;
    let base_y = f64::from(end.1) - dy / length * head_length;
    let wing = head_length * 0.55;
    for sign in [-1.0, 1.0] {
        let wing_x = base_x + sign * dy / length * wing;
        let wing_y = base_y - sign * dx / length * wing;
        line(
            image,
            end.0,
            end.1,
            wing_x.round() as i32,
            wing_y.round() as i32,
            color,
        );
    }
}

fn render_frame(
    objects: &[SceneObject],
    path: &[Keyframe],
    clock: FrameClock,
    frame: u32,
    title: &str,
    equation: &str,
    phase: &str,
    index: usize,
    is_path_animation: bool,
) -> Result<Vec<u8>, String> {
    let mut image = vec![0_u8; WIDTH * HEIGHT * 3];
    for pixel in image.chunks_exact_mut(3) {
        pixel.copy_from_slice(&[13, 23, 39]);
    }
    let grid = [27, 42, 59];
    for x in (20..WIDTH).step_by(40) {
        line(&mut image, x as i32, 63, x as i32, 225, grid);
    }
    for y in (70..226).step_by(40) {
        line(&mut image, 20, y, 460, y, grid);
    }
    line(&mut image, 20, 225, 460, 225, [144, 164, 184]);
    text(&mut image, 20, 18, title, 2, [240, 245, 250]);
    if !equation.is_empty() {
        text(
            &mut image,
            20,
            43,
            equation,
            1,
            [163, 183, 205],
        );
    }
    let caption = format!("{:02}  {}", index + 1, phase);
    text(&mut image, 20, 242, &caption, 2, [240, 200, 105]);

    if is_path_animation {
        let mut path_points: Vec<&SceneObject> = objects
            .iter()
            .filter(|item| item.primitive == Primitive::Circle && item.id <= 60)
            .collect();
        path_points.sort_by_key(|item| item.id);
        for pair in path_points.windows(2) {
            let (x0, y0) = screen_position(pair[0].x_from, pair[0].y_from);
            let (x1, y1) = screen_position(pair[1].x_from, pair[1].y_from);
            line(&mut image, x0, y0, x1, y1, [63, 191, 157]);
        }
    }
    for item in objects {
        let (x, y) = sample_object(item, frame);
        let (screen_x, screen_y) = screen_position(x, y);
        match item.primitive {
            Primitive::Circle if !is_path_animation || item.id <= 60 => {
                let radius = (item.extent_x as usize * WIDTH / 1_000_000) as i32;
                circle(&mut image, screen_x, screen_y, radius.max(1), item.color);
            }
            Primitive::Rect => {
                let (right, bottom) = screen_position(
                    x.saturating_add(item.extent_x),
                    y.saturating_add(item.extent_y),
                );
                for row in screen_y..=bottom {
                    line(&mut image, screen_x, row, right, row, item.color);
                }
            }
            Primitive::Line | Primitive::Arrow => {
                let start = screen_position(item.x_from, item.y_from);
                let stroke_width = (item.extent_x as usize * WIDTH / 1_000_000).max(1) as i32;
                stroke_line(
                    &mut image,
                    start.0,
                    start.1,
                    screen_x,
                    screen_y,
                    stroke_width,
                    item.color,
                );
                if item.primitive == Primitive::Arrow && (screen_x, screen_y) != start {
                    draw_arrow_head(&mut image, start, (screen_x, screen_y), item.color);
                }
            }
            Primitive::Circle => {}
        }
    }
    if is_path_animation {
        let progress = clock.progress(frame).map_err(str::to_string)?;
        let point = sample_keyframes(path, progress).map_err(str::to_string)?;
        circle(
            &mut image,
            (point.x as usize * WIDTH / 1_000_000) as i32,
            (point.y as usize * HEIGHT / 1_000_000) as i32,
            7,
            [255, 200, 87],
        );
    }
    Ok(image)
}

fn run() -> Result<(), String> {
    let args: Vec<String> = env::args().collect();
    if args.len() == 3 && args[1] != "--raw" {
        return source_map(&args);
    }
    if args.len() != 7 || args[1] != "--raw" {
        return Err(
            "usage: qcos_graphic --raw <QCS1 scene> <raw RGB output> <title> \
             <equation> <phase labels>"
                .into(),
        );
    }
    let source = fs::read(&args[2]).map_err(|error| format!("read scene: {error}"))?;
    let objects = parse_scene(&source)?;
    let mut path_circles: Vec<&SceneObject> = objects
        .iter()
        .filter(|item| item.primitive == Primitive::Circle && item.id <= 60)
        .collect();
    path_circles.sort_by_key(|item| item.id);
    let is_path_animation = path_circles.len() == 60
        && objects
            .iter()
            .filter(|item| item.primitive == Primitive::Circle && (1001..=1060).contains(&item.id))
            .count()
            == 60;
    let path: Vec<Keyframe> = path_circles
        .iter()
        .enumerate()
        .map(|(index, item)| Keyframe {
            progress: index as f32 / (path_circles.len() - 1) as f32,
            point: Point {
                x: item.x_from as f32,
                y: item.y_from as f32,
            },
        })
        .collect();
    let clock = FrameClock::new(FPS, FRAME_COUNT).map_err(str::to_string)?;
    let title = &args[4];
    if title.is_empty() || title.len() > 40 || !title.is_ascii() {
        return Err("title must contain 1 to 40 ASCII bytes".into());
    }
    let equation = &args[5];
    if equation.len() > 62 || !equation.is_ascii() {
        return Err("equation label must not exceed 62 ASCII bytes".into());
    }
    let phases: Vec<String> = args[6]
        .split('|')
        .map(|label| label.replace('_', " ").to_ascii_uppercase())
        .collect();
    if phases.is_empty()
        || phases.len() > 16
        || phases
            .iter()
            .any(|label| label.is_empty() || label.len() > 40)
    {
        return Err("phase labels must contain 1 to 16 labels of 1 to 40 bytes".into());
    }
    let file = fs::File::create(&args[3]).map_err(|error| format!("create raw frames: {error}"))?;
    let mut output = BufWriter::new(file);
    for frame in 0..FRAME_COUNT {
        let phase_index = frame as usize * phases.len() / FRAME_COUNT as usize;
        let image = render_frame(
            &objects,
            &path,
            clock,
            frame,
            title,
            equation,
            &phases[phase_index],
            phase_index,
            is_path_animation,
        )?;
        output
            .write_all(&image)
            .map_err(|error| format!("write raw frames: {error}"))?;
    }
    output
        .flush()
        .map_err(|error| format!("flush raw frames: {error}"))?;
    eprintln!("rendered {FRAME_COUNT} raw RGB frames");
    Ok(())
}

fn main() {
    if let Err(error) = run() {
        eprintln!("qcos_graphic: {error}");
        process::exit(2);
    }
}

#[cfg(test)]
mod tests {
    use super::{parse_scene, render_frame, sample_object, Primitive, SceneObject};
    use qcos_graphic::animation::FrameClock;

    fn arrow() -> SceneObject {
        SceneObject {
            id: 1,
            primitive: Primitive::Arrow,
            first_frame: 0,
            last_frame: 119,
            x_from: 100_000,
            y_from: 500_000,
            x_to: 900_000,
            y_to: 500_000,
            extent_x: 3_000,
            extent_y: 0,
            color: [255, 0, 0],
        }
    }

    fn arrow_scene_bytes() -> Vec<u8> {
        let mut bytes = b"QCS1".to_vec();
        for field in [480_u32, 270, 12, 10_000, 120, 1] {
            bytes.extend_from_slice(&field.to_le_bytes());
        }
        for field in [
            1_u32,
            4,
            0,
            119,
            100_000,
            500_000,
            900_000,
            500_000,
            3_000,
            0,
            0xff00_00ff,
        ] {
            bytes.extend_from_slice(&field.to_le_bytes());
        }
        bytes
    }

    #[test]
    fn qcs1_parser_accepts_and_bounds_arrow_primitives() {
        let objects = parse_scene(&arrow_scene_bytes()).unwrap();
        assert_eq!(objects.len(), 1);
        assert_eq!(objects[0].primitive, Primitive::Arrow);
        assert!(parse_scene(&arrow_scene_bytes()[..40]).is_err());
    }

    #[test]
    fn line_reveal_sampling_matches_scene_frame_boundaries() {
        let object = arrow();
        assert_eq!(sample_object(&object, 0), (100_000, 500_000));
        assert_eq!(sample_object(&object, 60), (503_361, 500_000));
        assert_eq!(sample_object(&object, 119), (900_000, 500_000));
    }

    #[test]
    fn renderer_draws_generic_arrow_geometry() {
        let image = render_frame(
            &[arrow()],
            &[],
            FrameClock::new(12, 120).unwrap(),
            119,
            "QCOS",
            "X = A COS(2 PI F T)",
            "VECTOR",
            0,
            false,
        )
        .unwrap();
        let end = (135 * 480 + 432) * 3;
        assert_eq!(&image[end..end + 3], &[255, 0, 0]);
    }
}
