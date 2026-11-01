/**
 * PETA-JKN Feature Flags
 * 
 * Controls UI feature visibility and rollout.
 * 
 * Product Decisions:
 * - ENABLE_NATIONAL_DIRECTORY_TAB: false
 *   The National Facility Directory tab is hidden by default from top navigation
 *   to keep Portal Rujukan FKTP as the primary flow. It can be re-enabled when
 *   live telemetry integration criteria are met.
 */
export const FEATURE_FLAGS = {
  ENABLE_NATIONAL_DIRECTORY_TAB: false,
  ENABLE_RISK_DASHBOARD_TAB: true,
};
