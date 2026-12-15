// Desenha os quadros do Reel no navegador (template/reel.html) e entrega ao ffmpeg.
// uso: node engine/quadros.js <dados.json> <saida_sem_audio.mp4>      -> vídeo mudo
//      node engine/quadros.js <dados.json> <capa.jpg> capa              -> capa
//      node engine/quadros.js <dados.json> <previa.jpg> previa <t1,t2,...> -> folha de quadros
const { chromium } = require("playwright");
const { spawn } = require("child_process");
const fs = require("fs"), path = require("path");

(async () => {
  const [dadosPath, saida, modo = "video", tempos = ""] = process.argv.slice(2);
  const dados = JSON.parse(fs.readFileSync(dadosPath, "utf8"));
  const fps = dados.fps || 30;
  const browser = await chromium.launch({ args: ["--allow-file-access-from-files"] });
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  const tpl = "file://" + path.resolve(__dirname, "..", "template", "reel.html");
  await page.goto(tpl);

  if (modo === "capa") {
    await page.evaluate(d => capa(d), dados);
    await page.waitForTimeout(200);
    await page.screenshot({ path: saida, type: "jpeg", quality: 92 });
    await browser.close(); return;
  }
  await page.evaluate(d => setup(d), dados);
  await page.waitForTimeout(200);

  if (modo === "previa") {
    // folha com vários quadros lado a lado (para conferência)
    const ts = tempos.split(",").map(Number);
    const tmp = [];
    for (const [i, t] of ts.entries()) {
      await page.evaluate(t => renderAt(t), t);
      const f = saida + `.${i}.jpg`; await page.screenshot({ path: f, type: "jpeg", quality: 80 }); tmp.push(f);
    }
    const n = tmp.length, cols = Math.min(n, 4), rows = Math.ceil(n / cols);
    const args = ["-y"]; tmp.forEach(f => args.push("-i", f));
    const fc = tmp.map((_, i) => `[${i}:v]scale=360:640[s${i}]`).join(";") + ";" +
      tmp.map((_, i) => `[s${i}]`).join("") + `xstack=inputs=${n}:layout=` +
      tmp.map((_, i) => `${(i % cols) * 360}_${Math.floor(i / cols) * 640}`).join("|") + `:fill=gray[o]`;
    await new Promise((res, rej) => { const p = spawn("ffmpeg", [...args, "-filter_complex", n > 1 ? fc : "[0:v]scale=360:640[o]", "-map", "[o]", saida], { stdio: "ignore" }); p.on("close", c => c ? rej(c) : res()); });
    tmp.forEach(f => fs.unlinkSync(f));
    await browser.close(); return;
  }

  const total = Math.ceil(dados.dur * fps);
  const ff = spawn("ffmpeg", ["-y", "-f", "image2pipe", "-framerate", String(fps), "-c:v", "mjpeg", "-i", "-",
    "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", String(fps), saida], { stdio: ["pipe", "ignore", "inherit"] });
  const t0 = Date.now();
  for (let i = 0; i < total; i++) {
    await page.evaluate(t => renderAt(t), i / fps);
    const buf = await page.screenshot({ type: "jpeg", quality: 92 });
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once("drain", r));
    if (i % 150 === 0) process.stderr.write(`quadro ${i}/${total} (${((Date.now() - t0) / 1000).toFixed(0)} s)\n`);
  }
  ff.stdin.end();
  await new Promise((res, rej) => ff.on("close", c => c ? rej(new Error("ffmpeg " + c)) : res()));
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
