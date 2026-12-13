#ifndef BSP_PID_H
#define BSP_PID_H

#ifdef __cplusplus
extern "C" {
#endif

/**
 * Discrete-time PID controller with conditional integration anti-windup
 * and first-order derivative low-pass filter.
 */
typedef struct {
    float kp;
    float ki;
    float kd;
    float out_min;
    float out_max;
    float d_alpha; /* Derivative low-pass filter factor in (0, 1], 1 = no filter */
    float integral;
    float prev_error;
    float prev_deriv;
    int initialized;
} bsp_pid_t;

void bsp_pid_init(bsp_pid_t *pid, float kp, float ki, float kd, float out_min, float out_max, float d_alpha);
void bsp_pid_reset(bsp_pid_t *pid);
float bsp_pid_step(bsp_pid_t *pid, float setpoint, float measurement, float dt_sec);

#ifdef __cplusplus
}
#endif

#endif /* BSP_PID_H */
