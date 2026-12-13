export interface HealthStatus {
  status: 'ok';
  service: string;
  phase: 'phase-0';
}

export function healthStatus(): HealthStatus {
  return { status: 'ok', service: 'backend', phase: 'phase-0' };
}
