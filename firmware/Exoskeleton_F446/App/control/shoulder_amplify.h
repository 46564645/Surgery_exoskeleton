#ifndef SHOULDER_AMPLIFY_H
#define SHOULDER_AMPLIFY_H
/* Movement-amplify decision logic for the shoulder.
 * Direction is tracked both ways, output only while raising.
 * The result is a rotor-side torque increment added on top of the gravity
 * baseline; it never replaces the baseline. */
#include <stdbool.h>
#include <stdint.h>

typedef struct {
    float increment_rotor_nm;      /* 0 = off. Unmeasured bench candidate. */
    float starting_velocity_rad_s; /* Joint speed that engages. */
    uint32_t suspension_ms;        /* Re-engage delay and hold after a direction change. */
    uint32_t ramp_ms;              /* 0 = instant; otherwise linear engage/release. */
    /* Positive-power gate: assist only while the joint accelerates in the
     * assisted direction (v * a > 0 and |a| >= this). 0 = gate off. During
     * deceleration the increment is withdrawn, so the person does not have to
     * brake against it. */
    float accel_gate_rad_s2;
} ShoulderAmplifyConfig;

typedef struct {
    bool engaged, raising, initial_movement, direction_changed;
    uint32_t direction_change_ms, engage_ms, step_ms;
    float scale;
    /* Previous sample, used to estimate the acceleration for the gate. */
    float last_velocity_rad_s;
    uint32_t last_ms;
    bool has_last;
} ShoulderAmplify;

bool ShoulderAmplify_ConfigValid(const ShoulderAmplifyConfig *config);
void ShoulderAmplify_Reset(ShoulderAmplify *amplify, uint32_t now_ms);
/* raise_velocity_rad_s is positive while the joint moves against gravity.
 * Returns the non-negative increment magnitude in rotor Nm. */
float ShoulderAmplify_Step(ShoulderAmplify *amplify, const ShoulderAmplifyConfig *config,
                           float raise_velocity_rad_s, uint32_t now_ms);
#endif
