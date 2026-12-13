#include "bsp_pid.h"

static float clampf(float val, float lo, float hi) {
    if (val < lo) return lo;
    if (val > hi) return hi;
    return val;
}

void bsp_pid_init(bsp_pid_t *pid, float kp, float ki, float kd, float out_min, float out_max, float d_alpha) {
    if (!pid) return;
    pid->kp = kp;
    pid->ki = ki;
    pid->kd = kd;
    pid->out_min = out_min;
    pid->out_max = out_max;
    pid->d_alpha = clampf(d_alpha, 0.01f, 1.0f);
    bsp_pid_reset(pid);
}

void bsp_pid_reset(bsp_pid_t *pid) {
    if (!pid) return;
    pid->integral = 0.0f;
    pid->prev_error = 0.0f;
    pid->prev_deriv = 0.0f;
    pid->initialized = 0;
}

float bsp_pid_step(bsp_pid_t *pid, float setpoint, float measurement, float dt_sec) {
    if (!pid || dt_sec <= 0.0f) {
        return 0.0f;
    }
    float err = setpoint - measurement;
    float p_term = pid->kp * err;

    float raw_deriv = 0.0f;
    if (pid->initialized) {
        raw_deriv = (err - pid->prev_error) / dt_sec;
    }
    float filt_deriv = pid->d_alpha * raw_deriv + (1.0f - pid->d_alpha) * pid->prev_deriv;
    float d_term = pid->kd * filt_deriv;

    float candidate_integral = pid->integral + pid->ki * err * dt_sec;
    float unsat = p_term + candidate_integral + d_term;
    float sat = clampf(unsat, pid->out_min, pid->out_max);

    /* Conditional integration anti-windup: freeze integral when saturated in same direction */
    if ((unsat == sat) || (unsat > pid->out_max && err < 0.0f) || (unsat < pid->out_min && err > 0.0f)) {
        pid->integral = clampf(candidate_integral, pid->out_min, pid->out_max);
    }

    pid->prev_error = err;
    pid->prev_deriv = filt_deriv;
    pid->initialized = 1;

    return clampf(p_term + pid->integral + d_term, pid->out_min, pid->out_max);
}
