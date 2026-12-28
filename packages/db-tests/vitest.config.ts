import { defineConfig } from 'vitest/config';

// These tests build a whole database in memory (every migration), so one test can take several seconds, and far longer on a busy computer.
// The default 5 s limit is meant for small unit tests. What a test checks is unchanged.
export default defineConfig({ test: { testTimeout: 60_000, hookTimeout: 120_000 } });
