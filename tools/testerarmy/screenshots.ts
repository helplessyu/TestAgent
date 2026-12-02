import { existsSync, readFileSync, writeFileSync } from 'node:fs';

const input = JSON.parse(readFileSync('input.json', 'utf8'));
let sequence = 0;
const name = (stage: string) => `stage-${String(++sequence).padStart(3, '0')}-${stage}`;

export function recordScreenshot(entry: any) {
  const index = existsSync('screenshots.json')
    ? JSON.parse(readFileSync('screenshots.json', 'utf8'))
    : { run_id: input.run_id, case_id: input.case_id, source_hash: input.source_hash, screenshots: [] };
  index.screenshots.push({ captured_at: new Date().toISOString(), ...entry });
  writeFileSync('screenshots.json', JSON.stringify(index, null, 2));
}

export async function captureObserved(context: any, observation: any, stage: string) {
  if (!observation.pixels) return { status: 'UNAVAILABLE', reason: observation.pixelsWithheld || 'PIXELS_UNAVAILABLE' };
  try {
    return { status: 'CAPTURED', artifact_id: await context.attachScreenshot(observation.pixels, name(stage)) };
  } catch (error: any) {
    return { status: 'UNAVAILABLE', reason: error.code || 'SCREENSHOT_FAILED' };
  }
}

export async function captureStage(app: any, stage: string, label: string, note: string) {
  let capture: any;
  try {
    capture = { status: 'CAPTURED', native_path: await app.screenshot(name(stage)) };
  } catch (error: any) {
    capture = { status: 'UNAVAILABLE', reason: error.code || 'SCREENSHOT_FAILED' };
  }
  recordScreenshot({ stage, label, note, ...capture });
}
