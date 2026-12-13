import { healthStatus } from './health';

// Phase 0 placeholder only: NestJS bootstrap lands in Phase 1 after
// Founder approval. No business features, no real auth, no production DB.
export function bootstrapStub(): string {
  const health = healthStatus();
  return `${health.service}:${health.status}:${health.phase}`;
}

if (require.main === module) {
  // eslint-disable-next-line no-console
  console.log(bootstrapStub());
}
