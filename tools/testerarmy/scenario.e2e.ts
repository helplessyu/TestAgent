import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { captureStage } from './screenshots.ts';

const require = createRequire(join(process.env.TESTERARMY_HOME!, 'package.json'));
const load = (name: string) => import(pathToFileURL(require.resolve(name)).href);
const { test } = await load('@e2e-dev/web');
const { credentials, expect } = await load('e2e');
const input = JSON.parse(readFileSync('input.json', 'utf8'));

test(input.case_id, async ({ app, agent, browser }: any) => {
  // Preserve the existing adapter's deterministic login; passwords stay opaque.
  if ([...(process.env.TESTERARMY_PASSWORD || '')].length < 6) {
    await app.open('/');
  } else {
    await app.open('/login');
    const user = credentials.user('test_user');
    await browser.locator('input[name="emailOrUsername"]').fill(user.username);
    await browser.locator('input[name="password"]').fill(user.password);
    await browser.locator('button[type="submit"]').click();
  }
  await expect(browser.locator('input[name="password"]')).toHaveCount(0);
  if (input.test_data.board_target) {
    await app.open(`/boards/${input.test_data.board_target.board_id}`);
  }
  await captureStage(app, 'preparation', '前置准备开始', '登录已完成，开始检查与满足原用例的前置条件。');
  try {
    await agent.act('使用后台已准备的本用例数据，完成登录、导航等 UI 前置条件。缺少业务数据时记录 FAIL，禁止通过页面补造。不要执行正式步骤。最终调用 record_preparation 保存 READY 或 FAIL 及逐项前置条件的真实观察。', { agent: 'preparation' });
  } catch (error: any) {
    if (!existsSync('preparation.json')) writeFileSync('preparation.json', JSON.stringify({
      run_id: input.run_id, case_id: input.case_id, source_hash: input.source_hash,
      status: 'FAIL', observed: `准备任务未完成：${error.code || 'AGENT_ERROR'}；${error.message || ''}`,
    }, null, 2));
    throw error;
  }
  const preparation = JSON.parse(readFileSync('preparation.json', 'utf8'));
  expect(preparation.status).toBe('READY');
  await captureStage(app, 'execution', '正式操作前', '保持前置准备后的页面状态，尚未执行原用例操作。');
  await agent.act('验证提供的原始用例。使用准备结果 {preparation} 和数据 {test_data}，保持当前会话并按原文操作步骤顺序执行；在各项预期实际发生时调用 record_check 记录判断和现场证据，覆盖所有编号。不能证明的项记录 FAIL 和 confirmed=false，说明原因，不用事后猜测替代中间状态。', {
    params: { preparation: JSON.stringify({
        status: preparation.status, observed: preparation.observed,
      }),
      test_data: JSON.stringify(preparation.test_data) },
  });
  await captureStage(app, 'execution', '正式操作后', '正式任务已返回；是否通过以逐项预期核验结果为准。');
  const record = JSON.parse(readFileSync('checks.json', 'utf8'));
  expect(record.checks.length).toBe(input.expected.length);
  for (const check of record.checks) expect(check.status).toBe('PASS');
});
