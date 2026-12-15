// Print do topo de uma matéria/página, em tela de celular, para a cena "print".
// uso: node engine/print_manchete.js <url> <saida.png> [altura_px=1400]
// Depois abra a imagem com Read: a manchete precisa estar legível e sem banner cobrindo.
const { chromium } = require("playwright");
(async () => {
  const [url, saida, alt = "1400"] = process.argv.slice(2);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 430, height: Number(alt) / 2.5 }, deviceScaleFactor: 2.5, locale: "pt-BR",
    userAgent: "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Mobile Safari/537.36" });
  await p.goto(url, { waitUntil: "domcontentloaded", timeout: 45000 });
  await p.waitForTimeout(2500);
  // fecha/esconde avisos de cookie, paywall leve e banners fixos
  await p.evaluate(() => {
    const ruim = /cookie|consent|lgpd|privacidade|newsletter|paywall|banner|modal|overlay|popup|notifica/i;
    document.querySelectorAll("body *").forEach(el => {
      const st = getComputedStyle(el);
      if ((st.position === "fixed" || st.position === "sticky") && (ruim.test(el.className + " " + el.id) || el.offsetHeight < 260)) el.style.display = "none";
    });
    document.querySelectorAll("[class*=cookie],[id*=cookie],[class*=consent],[id*=consent],[class*=lgpd]").forEach(el => el.style.display = "none");
    document.body.style.overflow = "auto";
  });
  // rola até a manchete (h1), deixando um respiro em cima
  await p.evaluate(() => { const h = document.querySelector("h1"); if (h) window.scrollTo(0, Math.max(0, h.getBoundingClientRect().top + window.scrollY - 40)); });
  await p.waitForTimeout(800);
  await p.screenshot({ path: saida });
  await b.close();
  console.log("ok", saida);
})().catch(e => { console.error("falhou:", e.message); process.exit(1); });
