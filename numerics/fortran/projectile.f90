module qcos_projectile
  use, intrinsic :: iso_c_binding, only: c_double, c_int
  use, intrinsic :: ieee_arithmetic, only: ieee_is_finite, ieee_value, ieee_quiet_nan
  implicit none
contains
  integer(c_int) function projectile_state(x0, y0, v0, angle_degrees, &
      gravity, time_seconds, x, y, velocity_x, velocity_y) &
      bind(C, name="qcos_projectile_state")
    real(c_double), value :: x0, y0, v0, angle_degrees, gravity, time_seconds
    real(c_double), intent(out) :: x, y, velocity_x, velocity_y
    real(c_double), parameter :: pi = 3.1415926535897932384626433832795_c_double
    real(c_double) :: angle_radians

    projectile_state = 0_c_int
    if (.not. ieee_is_finite(x0) .or. .not. ieee_is_finite(y0) .or. &
        .not. ieee_is_finite(v0) .or. .not. ieee_is_finite(angle_degrees) .or. &
        .not. ieee_is_finite(gravity) .or. .not. ieee_is_finite(time_seconds) .or. &
        abs(x0) > 1.0e6_c_double .or. abs(y0) > 1.0e6_c_double .or. &
        v0 <= 0.0_c_double .or. v0 > 1000.0_c_double .or. &
        angle_degrees < 0.0_c_double .or. angle_degrees > 90.0_c_double .or. &
        gravity <= 0.0_c_double .or. gravity > 100.0_c_double .or. &
        time_seconds < 0.0_c_double .or. time_seconds > 600.0_c_double) then
      x = ieee_value(0.0_c_double, ieee_quiet_nan)
      y = ieee_value(0.0_c_double, ieee_quiet_nan)
      velocity_x = ieee_value(0.0_c_double, ieee_quiet_nan)
      velocity_y = ieee_value(0.0_c_double, ieee_quiet_nan)
      return
    end if

    angle_radians = angle_degrees * pi / 180.0_c_double
    velocity_x = v0 * cos(angle_radians)
    velocity_y = v0 * sin(angle_radians) - gravity * time_seconds
    x = x0 + velocity_x * time_seconds
    y = y0 + v0 * sin(angle_radians) * time_seconds - &
        0.5_c_double * gravity * time_seconds * time_seconds
    projectile_state = 1_c_int
  end function projectile_state

  function projectile_y(v0, angle_degrees, gravity, time_seconds) result(y) &
      bind(C, name="qcos_projectile_y")
    real(c_double), value :: v0, angle_degrees, gravity, time_seconds
    real(c_double) :: y
    real(c_double), parameter :: pi = 3.1415926535897932384626433832795_c_double

    if (.not. ieee_is_finite(v0) .or. .not. ieee_is_finite(angle_degrees) .or. &
        .not. ieee_is_finite(gravity) .or. .not. ieee_is_finite(time_seconds) .or. &
        v0 < 0.0_c_double .or. gravity <= 0.0_c_double .or. &
        angle_degrees < 0.0_c_double .or. angle_degrees > 90.0_c_double .or. &
        time_seconds < 0.0_c_double) then
      y = ieee_value(0.0_c_double, ieee_quiet_nan)
      return
    end if
    y = v0 * sin(angle_degrees * pi / 180.0_c_double) * time_seconds - &
        0.5_c_double * gravity * time_seconds * time_seconds
  end function projectile_y

  integer(c_int) function projectile_samples(v0, angle_degrees, gravity, &
      flight_time, sample_count, x_values, y_values) &
      bind(C, name="qcos_projectile_samples")
    real(c_double), value :: v0, angle_degrees, gravity, flight_time
    integer(c_int), value :: sample_count
    real(c_double), intent(out) :: x_values(*), y_values(*)
    real(c_double), parameter :: pi = 3.1415926535897932384626433832795_c_double
    real(c_double) :: angle_radians, time_seconds
    integer(c_int) :: i

    projectile_samples = 0_c_int
    if (.not. ieee_is_finite(v0) .or. .not. ieee_is_finite(angle_degrees) .or. &
        .not. ieee_is_finite(gravity) .or. .not. ieee_is_finite(flight_time) .or. &
        v0 <= 0.0_c_double .or. gravity <= 0.0_c_double .or. &
        angle_degrees <= 0.0_c_double .or. angle_degrees >= 90.0_c_double .or. &
        flight_time <= 0.0_c_double .or. sample_count < 2_c_int .or. &
        sample_count > 60_c_int) return

    angle_radians = angle_degrees * pi / 180.0_c_double
    do i = 0_c_int, sample_count - 1_c_int
      time_seconds = flight_time * real(i, c_double) / &
          real(sample_count - 1_c_int, c_double)
      x_values(i + 1_c_int) = v0 * cos(angle_radians) * time_seconds
      y_values(i + 1_c_int) = projectile_y( &
          v0, angle_degrees, gravity, time_seconds)
      if (abs(y_values(i + 1_c_int)) < 1.0e-12_c_double) &
          y_values(i + 1_c_int) = 0.0_c_double
    end do
    projectile_samples = 1_c_int
  end function projectile_samples

  integer(c_int) function oscillator_samples(amplitude, frequency_hz, &
      duration_seconds, sample_count, x_values, y_values) &
      bind(C, name="qcos_oscillator_samples")
    real(c_double), value :: amplitude, frequency_hz, duration_seconds
    integer(c_int), value :: sample_count
    real(c_double), intent(out) :: x_values(*), y_values(*)
    real(c_double), parameter :: pi = 3.1415926535897932384626433832795_c_double
    real(c_double) :: time_seconds
    integer(c_int) :: i

    oscillator_samples = 0_c_int
    if (.not. ieee_is_finite(amplitude) .or. &
        .not. ieee_is_finite(frequency_hz) .or. &
        .not. ieee_is_finite(duration_seconds) .or. &
        amplitude <= 0.0_c_double .or. amplitude > 100.0_c_double .or. &
        frequency_hz < 0.1_c_double .or. frequency_hz > 1.0_c_double .or. &
        duration_seconds <= 0.0_c_double .or. &
        duration_seconds > 60.0_c_double .or. &
        sample_count < 2_c_int .or. sample_count > 60_c_int) return

    do i = 0_c_int, sample_count - 1_c_int
      time_seconds = duration_seconds * real(i, c_double) / &
          real(sample_count - 1_c_int, c_double)
      x_values(i + 1_c_int) = amplitude * cos( &
          2.0_c_double * pi * frequency_hz * time_seconds)
      y_values(i + 1_c_int) = 0.0_c_double
    end do
    oscillator_samples = 1_c_int
  end function oscillator_samples
end module qcos_projectile
