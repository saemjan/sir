#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Point {
    pub x: f32,
    pub y: f32,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Keyframe {
    pub progress: f32,
    pub point: Point,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct FrameClock {
    frames_per_second: u32,
    frame_count: u32,
}

impl FrameClock {
    pub fn new(frames_per_second: u32, frame_count: u32) -> Result<Self, &'static str> {
        if frames_per_second == 0 || frame_count < 2 {
            return Err("frame rate must be positive and frame count must be at least two");
        }
        Ok(Self {
            frames_per_second,
            frame_count,
        })
    }

    pub fn time_seconds(self, frame: u32) -> Result<f32, &'static str> {
        if frame >= self.frame_count {
            return Err("frame index is outside the clock");
        }
        Ok(frame as f32 / self.frames_per_second as f32)
    }

    pub fn progress(self, frame: u32) -> Result<f32, &'static str> {
        if frame >= self.frame_count {
            return Err("frame index is outside the clock");
        }
        Ok(frame as f32 / (self.frame_count - 1) as f32)
    }
}

pub fn ease_in_out(progress: f32) -> Result<f32, &'static str> {
    if !progress.is_finite() || !(0.0..=1.0).contains(&progress) {
        return Err("animation progress must be finite and between zero and one");
    }
    Ok(progress * progress * (3.0 - 2.0 * progress))
}

pub fn sample_polyline(points: &[Point], progress: f32) -> Result<Point, &'static str> {
    if points.len() < 2 {
        return Err("animation path must contain at least two points");
    }
    if !progress.is_finite() || !(0.0..=1.0).contains(&progress) {
        return Err("animation progress must be finite and between zero and one");
    }
    if points.iter().any(|point| !point.x.is_finite() || !point.y.is_finite()) {
        return Err("animation path coordinates must be finite");
    }

    let position = progress * (points.len() - 1) as f32;
    let start_index = (position.floor() as usize).min(points.len() - 2);
    let segment_progress = position - start_index as f32;
    let start = points[start_index];
    let end = points[start_index + 1];
    Ok(Point {
        x: start.x + (end.x - start.x) * segment_progress,
        y: start.y + (end.y - start.y) * segment_progress,
    })
}

pub fn sample_keyframes(
    keyframes: &[Keyframe],
    progress: f32,
) -> Result<Point, &'static str> {
    if keyframes.len() < 2 {
        return Err("animation must contain at least two keyframes");
    }
    if !progress.is_finite() || !(0.0..=1.0).contains(&progress) {
        return Err("animation progress must be finite and between zero and one");
    }
    if keyframes.iter().any(|keyframe| {
        !keyframe.progress.is_finite()
            || !(0.0..=1.0).contains(&keyframe.progress)
            || !keyframe.point.x.is_finite()
            || !keyframe.point.y.is_finite()
    }) || keyframes.windows(2).any(|pair| {
        pair[0].progress >= pair[1].progress
    }) || keyframes[0].progress != 0.0
        || keyframes[keyframes.len() - 1].progress != 1.0
    {
        return Err("keyframes must be finite, ordered, and span zero to one");
    }

    let segment = keyframes
        .windows(2)
        .find(|pair| progress <= pair[1].progress)
        .unwrap_or(&keyframes[keyframes.len() - 2..]);
    let segment_progress =
        (progress - segment[0].progress) / (segment[1].progress - segment[0].progress);
    Ok(Point {
        x: segment[0].point.x
            + (segment[1].point.x - segment[0].point.x) * segment_progress,
        y: segment[0].point.y
            + (segment[1].point.y - segment[0].point.y) * segment_progress,
    })
}

#[cfg(test)]
mod tests {
    use super::{
        ease_in_out, sample_keyframes, sample_polyline, FrameClock, Keyframe, Point,
    };

    #[test]
    fn frame_clock_maps_boundaries_to_scene_time() {
        let clock = FrameClock::new(12, 120).unwrap();
        assert_eq!(clock.time_seconds(0).unwrap(), 0.0);
        assert_eq!(clock.time_seconds(12).unwrap(), 1.0);
        assert_eq!(clock.progress(119).unwrap(), 1.0);
        assert!(clock.time_seconds(120).is_err());
    }

    #[test]
    fn easing_has_fixed_endpoints_and_midpoint() {
        assert_eq!(ease_in_out(0.0).unwrap(), 0.0);
        assert_eq!(ease_in_out(0.5).unwrap(), 0.5);
        assert_eq!(ease_in_out(1.0).unwrap(), 1.0);
        assert!(ease_in_out(f32::NAN).is_err());
    }

    #[test]
    fn path_sampling_interpolates_and_rejects_invalid_input() {
        let points = [
            Point { x: 0.0, y: 0.0 },
            Point { x: 10.0, y: 20.0 },
            Point { x: 20.0, y: 0.0 },
        ];
        assert_eq!(
            sample_polyline(&points, 0.25).unwrap(),
            Point { x: 5.0, y: 10.0 },
        );
        assert_eq!(sample_polyline(&points, 1.0).unwrap(), points[2]);
        assert!(sample_polyline(&points[..1], 0.5).is_err());
        assert!(sample_polyline(&points, 1.1).is_err());
    }

    #[test]
    fn keyframes_sample_nonuniform_timing_and_reject_invalid_sequences() {
        let keyframes = [
            Keyframe {
                progress: 0.0,
                point: Point { x: 0.0, y: 0.0 },
            },
            Keyframe {
                progress: 0.25,
                point: Point { x: 10.0, y: 20.0 },
            },
            Keyframe {
                progress: 1.0,
                point: Point { x: 40.0, y: 0.0 },
            },
        ];
        assert_eq!(
            sample_keyframes(&keyframes, 0.625).unwrap(),
            Point { x: 25.0, y: 10.0 },
        );
        assert_eq!(sample_keyframes(&keyframes, 1.0).unwrap(), keyframes[2].point);
        assert!(sample_keyframes(&keyframes[1..], 0.5).is_err());
        assert!(sample_keyframes(
            &[
                keyframes[0],
                keyframes[0],
                keyframes[2],
            ],
            0.5,
        )
        .is_err());
    }
}
