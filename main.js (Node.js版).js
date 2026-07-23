const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');
const readline = require('readline');

function findFfmpeg() {
  const npmPath = path.join(process.env.APPDATA, 'VClaw', 'npm-global', 'node_modules',
    '@ffmpeg-installer', 'ffmpeg', 'node_modules', '@ffmpeg-installer', 'win32-x64', 'ffmpeg.exe');
  if (fs.existsSync(npmPath)) return npmPath;
  try { execSync('ffmpeg -version', { stdio: 'ignore' }); return 'ffmpeg'; } catch (e) {}
  return null;
}

const FFMPEG = findFfmpeg();
if (!FFMPEG) { console.log('未找到 ffmpeg'); process.exit(1); }

const rl = readline.createInterface({ input: process.stdin, output: process.stdout });
function ask(q) { return new Promise(resolve => rl.question(q, resolve)); }

function getPairs(dir) {
  const items = fs.readdirSync(dir);
  const mp4 = {}, mp3 = new Set();
  for (const f of items) {
    const fp = path.join(dir, f);
    if (!fs.statSync(fp).isFile()) continue;
    const ext = path.extname(f).toLowerCase(), base = path.basename(f, ext);
    if (ext === '.mp4' && !base.includes('(合成)')) mp4[base] = fp;
    else if (ext === '.mp3') mp3.add(base);
  }
  return Object.entries(mp4).filter(([b]) => mp3.has(b)).map(([b, v]) => ({ base: b, video: v, audio: path.join(dir, b + '.mp3') }));
}

async function main() {
  console.log('\n音视频合成工具 (Node.js 版)\n');
  const pairs = getPairs(process.cwd());
  if (!pairs.length) { console.log('未找到匹配文件'); rl.close(); return; }
  pairs.forEach((p, i) => console.log(`  [${i+1}] ${p.base}.mp4 + ${p.base}.mp3`));
  const ans = await ask('\n确认合成？(y/n): ');
  if (ans.toLowerCase() !== 'y') { console.log('已取消'); rl.close(); return; }

  let success = 0, fail = 0;
  for (let i = 0; i < pairs.length; i++) {
    const p = pairs[i], out = path.join(process.cwd(), `${p.base}(合成).mp4`);
    process.stdout.write(`[${i+1}/${pairs.length}] ${p.base}... `);
    try {
      execSync(`"${FFMPEG}" -i "${p.video}" -i "${p.audio}" -c:v copy -c:a aac -map 0:v:0 -map 1:a:0 -shortest "${out}" -y`, { stdio: 'ignore', timeout: 600000 });
      if (fs.existsSync(out) && fs.statSync(out).size > 0) {
        console.log(`OK! ${(fs.statSync(out).size/1024).toFixed(0)}KB`); success++;
      } else { console.log('失败'); fail++; }
    } catch (e) {
      if (fs.existsSync(out) && fs.statSync(out).size > 0) {
        console.log(`OK! ${(fs.statSync(out).size/1024).toFixed(0)}KB`); success++;
      } else { console.log('失败'); fail++; }
    }
  }
  console.log(`\n完成！成功 ${success} 个，失败 ${fail} 个`);
  rl.close();
}

main();
