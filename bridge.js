"use strict";
/* Ponte mínima JS <-> Python.
   TODA a lógica do Bar Tycoon está nos módulos .py (Python via Pyodide).
   Este arquivo só: carrega o Pyodide, busca o game.py, chama
   py_init/py_tick/py_action/py_key e injeta no DOM o HTML/estado
   que o Python devolve. Nenhuma regra do jogo mora aqui. */
(function () {
  const $ = id => document.getElementById(id);
  const SAVE_KEY = "bartycoon_python_v1";
  const MODULES = ["catalog", "part", "customer", "characters", "salon", "customers",
                   "economy", "flow", "manager", "staff", "progress", "panels", "game"];
  const TAB_ORDER = ["estoque", "equipe", "melhorias", "producao", "metas", "concursos"];
  // Celular: tela estreita ou dedo como ponteiro principal
  const touchUi = () => window.matchMedia("(max-width:760px), (pointer:coarse)").matches;
  // Celular em pé: abas viram uma gaveta que abre por cima do salão
  const sheetUi = () => window.matchMedia("(max-width:760px) and (orientation:portrait)").matches;
  // Computador: mouse e janela larga (botões de servir numa doca embaixo do salão)
  const DESK_MQ = "(min-width:761px) and (pointer:fine)";
  const deskUi = () => window.matchMedia(DESK_MQ).matches;
  let dayClosed = false, modalShownAt = 0;
  let py = null, lastTick = 0, modalAct = "", soundOn = true, audioCtx = null;
  let musicLevel = 0, musicPaused = false, autoModal = null;
  const playMusic = () => window.barMusic && window.barMusic(musicLevel, soundOn && !musicPaused);
  let lastAlert = null, lastStaff = null, lastToasts = "", lastFlow = null;

  try { soundOn = localStorage.getItem("bartycoon_python_sound") !== "off"; } catch (e) {}

  function setLoad(pct, msg) {
    $("loadFill").style.width = pct + "%";
    if (msg) $("loadMsg").textContent = msg;
  }
  function loadError(err) {
    $("loadMsg").textContent = "Não consegui carregar o Python do jogo. 😕";
    const e = $("loadErr");
    e.classList.remove("hidden");
    e.innerHTML = "Confira sua internet e recarregue a página. Se continuar, " +
      "a versão clássica segue no ar em " +
      '<a href="https://arcade-do-salomao.pages.dev/bar-tycoon.html" style="color:#ffb340">' +
      "arcade-do-salomao.pages.dev/bar-tycoon.html</a>.<br><small>" +
      String(err && err.message || err).slice(0, 200) + "</small>";
  }

  function beep(freq, dur, type, vol) {
    if (!soundOn) return;
    try {
      audioCtx = audioCtx || new (window.AudioContext || window.webkitAudioContext)();
      const o = audioCtx.createOscillator(), g = audioCtx.createGain();
      o.type = type || "sine"; o.frequency.value = freq;
      g.gain.setValueAtTime(vol || 0.05, audioCtx.currentTime);
      g.gain.exponentialRampToValueAtTime(0.0001, audioCtx.currentTime + dur);
      o.connect(g); g.connect(audioCtx.destination);
      o.start(); o.stop(audioCtx.currentTime + dur);
    } catch (e) {}
  }
  function playSound(name) {
    if (name === "coin") { beep(1320, .09, "square", .03); setTimeout(() => beep(1760, .12, "square", .03), 60); }
    if (name === "goal") { beep(880, .15, "triangle", .06); setTimeout(() => beep(1174, .2, "triangle", .06), 130); }
  }
  function floater(text) {
    const scene = $("barScene"); if (!scene) return;
    const el = document.createElement("div");
    el.textContent = text;
    el.style.cssText = "position:absolute;z-index:5;font-family:var(--mono);font-weight:900;color:#39ff6a;" +
      "text-shadow:0 0 10px rgba(57,255,106,.8);pointer-events:none;transition:all .9s ease-out;" +
      "left:" + (18 + Math.random() * 64) + "%;top:34%;opacity:1";
    scene.appendChild(el);
    requestAnimationFrame(() => { el.style.top = "12%"; el.style.opacity = "0"; });
    setTimeout(() => el.remove(), 950);
  }
  function showModal(title, body, btn, act) {
    if (act === "next-day" && touchUi()) {   // no celular: sem tecla, basta tocar na tela
      btn = (btn || "").replace(/\s*\(tecla N\)/, "");
      body = (body || "").replace(/\n\n☀️ O botão\/tecla N[\s\S]*$/,
        "\n\n☀️ Toque em qualquer lugar da tela para abrir o próximo dia.");
    }
    $("modalTitle").textContent = title;
    $("modalBody").textContent = body;
    $("modalBtn").textContent = btn || "Continuar";
    modalAct = act || "";
    modalShownAt = performance.now();
    $("modalBackdrop").classList.remove("hidden");
  }

  function apply(snapJson) {
    if (!snapJson) return;
    const s = JSON.parse(snapJson);
    $("barMoney").textContent = s.money;
    $("barMoney").style.color = s.moneyNeg ? "#ff6b6b" : "";
    $("barDay").textContent = s.day;
    $("barClock").textContent = s.clock;
    $("barRep").textContent = s.rep;
    $("barClean").textContent = s.clean;
    $("barOcc").textContent = s.occ;
    $("barLevelName").textContent = s.levelName;
    $("barNeonSign").textContent = s.neon;
    $("barNextClient").textContent = s.nextClient;
    $("comboStat").hidden = !s.combo;
    if (s.combo) $("barCombo").textContent = "x" + s.combo;
    document.querySelectorAll(".speed-btn").forEach(b =>
      b.classList.toggle("active", +b.dataset.speed === s.speed));
    $("barPause").innerHTML = (s.paused ? "▶ Continuar" : "⏸ Pausar") + " <kbd>P</kbd>";
    const sn = $("barServeNext");
    sn.disabled = s.serveNextDisabled;
    sn.innerHTML = s.serveNextLabel + " <kbd>S</kbd>";
    const sb = $("barServeBatch");
    sb.disabled = s.batchDisabled;
    sb.innerHTML = s.batchLabel + " <kbd>B</kbd>";
    $("dayFill").style.width = s.dayPct + "%";
    $("dayDot").style.left = s.dayPct + "%";
    $("queueBadge").classList.toggle("hidden", s.queue <= 0);
    $("queueCount").textContent = s.queue;
    const ql = $("queueLayer");
    const qhtml = s.queueHtml;
    if (ql.innerHTML !== qhtml) ql.innerHTML = qhtml;
    $("barEmpty").style.display = s.empty ? "block" : "none";
    if (s.alertHtml !== lastAlert) { lastAlert = s.alertHtml; $("alertSlot").innerHTML = s.alertHtml; }
    if (s.flowHtml !== lastFlow) { lastFlow = s.flowHtml; $("flowSlot").innerHTML = s.flowHtml; }
    const od = $("barOpenDay");
    od.disabled = !s.openDayEnabled;
    od.innerHTML = s.openDayLabel + " <kbd>N</kbd>";
    od.title = s.openDayEnabled
      ? "Abrir o próximo dia (atalho: N)"
      : "Abrir o próximo dia (atalho: N) — só fica disponível após o fechamento do dia, às 2h";
    od.classList.toggle("ready", !!s.openDayEnabled);
    dayClosed = !!s.openDayEnabled;
    document.body.classList.toggle("day-closed", dayClosed);
    if (dayClosed) $("openDayHint").textContent = deskUi()
      ? "☀️ Clique no salão ou aperte N para " + s.openDayLabel.replace(/^☀️\s*/, "").toLowerCase()
      : "☀️ Toque em qualquer lugar para " + s.openDayLabel.replace(/^☀️\s*/, "").toLowerCase();
    if (s.staffHtml !== lastStaff) { lastStaff = s.staffHtml; $("staffLayer").innerHTML = s.staffHtml; }
    if (s.sceneHtml !== null) $("sceneSlot").innerHTML = s.sceneHtml;
    if (s.panelHtml !== null) {
      const panel = $("tabPanel"), keep = panel.scrollTop;
      panel.innerHTML = s.panelHtml;
      panel.scrollTop = keep;
    }
    document.querySelectorAll(".bar-tab").forEach(t =>
      t.classList.toggle("active", t.dataset.tab === s.tab));
    $("tabBtnMetas").innerHTML = "🎯 Metas" + (s.goalsReady ? " 🎁" + s.goalsReady : "") + " <kbd>T</kbd>";
    $("tabBtnConcursos").innerHTML = "🏆 Concursos" + (s.contestsReady ? " 🎁" + s.contestsReady : "") + " <kbd>C</kbd>";
    if (!$("mgmtOverlay").classList.contains("hidden")) $("mgmtBody").innerHTML = s.mgmtHtml;
    else $("mgmtBody").dataset.html = s.mgmtHtml;
    // paciência: largura da barra + segundos, sem reconstruir a cena
    for (const [id, [pct, secs, waiting]] of Object.entries(s.patience)) {
      const bar = document.querySelector('[data-patience="' + id + '"]');
      if (bar) {
        bar.style.width = (waiting ? pct : 100) + "%";
        bar.classList.toggle("low", waiting && pct < 30);
      }
      const sec = document.querySelector('[data-psec="' + id + '"]');
      if (sec) sec.textContent = waiting ? " ⏳" + secs + "s" : "";
    }
    const toasts = s.toasts.map(t =>
      '<div class="bar-toast">' + t.replace(/&/g, "&amp;").replace(/</g, "&lt;") + "</div>").join("");
    if (toasts !== lastToasts) { lastToasts = toasts; $("barToasts").innerHTML = toasts; }
    for (const ev of s.events) {
      if (ev.type === "floater") floater(ev.text);
      else if (ev.type === "sound") playSound(ev.name);
      else if (ev.type === "bartender") {
        const bt = $("bartender");
        bt.classList.remove("serving"); void bt.offsetWidth; bt.classList.add("serving");
      } else if (ev.type === "manager_note") {
        const n = $("managerNote");
        n.textContent = ev.text; n.classList.remove("hidden");
      } else if (ev.type === "fullscreen") {
        if (window.__btFullscreen) window.__btFullscreen();
      } else if (ev.type === "tutorial") {
        $("tutorialBackdrop").classList.remove("hidden");
      } else if (ev.type === "modal") {
        showModal(ev.title, ev.body, ev.btn, ev.act);
        clearTimeout(autoModal);
        if (ev.auto) autoModal = setTimeout(() => {     // o Gestor fecha o aviso e, no fechamento, reabre o bar
          if ($("modalBackdrop").classList.contains("hidden") || modalAct !== (ev.act || "")) return;
          $("modalBackdrop").classList.add("hidden");
          modalAct = "";
          if (ev.act === "next-day") call("py_action", "manager-open", -1);
        }, 3000);
      }
    }
    musicLevel = s.music; musicPaused = s.paused; playMusic();
    if (s.save) { try { localStorage.setItem(SAVE_KEY, s.save); } catch (e) {} }
  }

  function call(fn, ...args) {
    try { apply(py[fn](...args)); }
    catch (e) { console.error("Erro no Python do jogo:", e); }
  }

  function tickLoop() {
    const now = performance.now();
    const dt = (now - lastTick) / 1000;
    lastTick = now;
    if ($("modalBackdrop").classList.contains("hidden") &&
        $("tutorialBackdrop").classList.contains("hidden")) {
      call("py_tick", dt, Date.now());
    }
  }

  // Peças da versão de celular, montadas aqui para o index.html continuar igual
  function installMobileUi() {
    const css = document.createElement("link");
    css.rel = "stylesheet"; css.href = "mobile.css";
    document.head.appendChild(css);
    const hint = document.createElement("div");
    hint.className = "open-day-hint"; hint.id = "openDayHint"; hint.setAttribute("aria-hidden", "true");
    $("barScene").appendChild(hint);
    const close = document.createElement("button");
    close.className = "sheet-close"; close.id = "sheetClose"; close.type = "button";
    close.setAttribute("aria-label", "Fechar painel"); close.textContent = "✕ fechar";
    $("tabPanel").after(close);
    const card = document.querySelector("#tutorialBackdrop .tutorial-card");
    const ol = card.querySelector("ol");
    ol.classList.add("kbd-only");
    const touchOl = document.createElement("ol");
    touchOl.className = "touch-only";
    touchOl.innerHTML =
      "<li><b>Sirva rápido:</b> toque no balão do pedido ou no botão “Servir próximo”, lá embaixo. " +
      "Os selos <b>1º 2º 3º</b> mostram quem está mais impaciente.</li>" +
      "<li><b>Servir lote:</b> com a casa cheia, “Servir lote” atende os 3 mais urgentes de uma vez. " +
      "Servir em sequência rápida cria <b>combo 🔥</b> e gorjeta extra.</li>" +
      "<li><b>Não fique sem estoque:</b> quando aparecer o aviso vermelho, toque em “📦 Repor o que falta”. " +
      "Se o caixa apertar, use o crédito de emergência na aba Estoque.</li>" +
      "<li><b>Cresça:</b> as abas lá embaixo abrem Estoque, Equipe, Melhorias, Produção, Metas e Concursos. " +
      "O <b>Gestor</b> ajusta preços e repõe estoque sozinho. Preço alto espanta cliente!</li>" +
      "<li><b>Velocidade 1x–5x</b> acelera tudo, inclusive a entrada de clientes. O dia fecha às 2h: " +
      "salários e aluguel saem no fechamento, e depois é só <b>tocar em qualquer lugar da tela</b> " +
      "para abrir o próximo dia.</li>" +
      "<li><b>Happy hour</b> (R$ 80) enche a casa por 2h de jogo.</li>";
    ol.before(touchOl);
    const tap = document.createElement("p");
    tap.className = "touch-only tap-hint"; tap.textContent = "ou toque em qualquer lugar da tela";
    $("tutorialBtn").after(tap);
  }

  // Peças da versão de computador: doca de servir embaixo do salão e botão de atalhos
  function installDesktopUi() {
    const css = document.createElement("link");
    css.rel = "stylesheet"; css.href = "desktop.css";
    document.head.appendChild(css);
    const dock = document.createElement("div");
    dock.className = "serve-dock"; dock.id = "serveDock";
    dock.setAttribute("role", "group"); dock.setAttribute("aria-label", "Servir");
    $("barScene").after(dock);
    const help = document.createElement("button");
    help.className = "chip help-chip"; help.id = "barHelp"; help.type = "button";
    help.title = "Ver todos os atalhos de teclado (?)";
    help.innerHTML = "⌨ Atalhos <kbd>?</kbd>";
    $("barResetTop").before(help);
    const place = () => {
      const tb = document.querySelector(".bar-toolbar");
      if (deskUi()) {
        dock.append($("barOpenDay"), $("barCleanBtn"), $("barServeBatch"), $("barServeNext"));
      } else if ($("barServeNext").parentElement === dock) {
        $("barResetTop").before($("barOpenDay"), $("barCleanBtn"));
        tb.append($("barServeBatch"), $("barServeNext"));
        help.before($("barOpenDay"), $("barCleanBtn"));
      }
    };
    place();
    const mq = window.matchMedia(DESK_MQ);
    if (mq.addEventListener) mq.addEventListener("change", place);
  }

  function bindUi() {
    installMobileUi();
    installDesktopUi();
    const speeds = [...document.querySelectorAll(".speed-btn")].map(b => +b.dataset.speed);
    document.querySelectorAll(".speed-btn").forEach(b =>
      b.addEventListener("pointerdown", e => {
        e.preventDefault();
        let sp = +b.dataset.speed;
        // no celular só aparece a velocidade atual: cada toque passa para a próxima (1x→2x→3x→5x→1x)
        if (sheetUi() && b.classList.contains("active")) sp = speeds[(speeds.indexOf(sp) + 1) % speeds.length];
        call("py_action", "speed", sp);
      }));
    $("barPause").addEventListener("click", () => call("py_action", "pause", -1));
    $("barCleanBtn").addEventListener("pointerdown", e => { e.preventDefault(); call("py_action", "clean", -1); });
    $("barServeNext").addEventListener("pointerdown", e => { e.preventDefault(); call("py_action", "serve-next", -1); });
    $("barServeBatch").addEventListener("pointerdown", e => { e.preventDefault(); call("py_action", "serve-batch", -1); });
    document.querySelectorAll(".bar-tab").forEach(tab =>
      tab.addEventListener("click", () => {
        if (sheetUi()) {   // tocar na aba aberta fecha a gaveta; outra aba abre
          const open = document.body.classList.contains("sheet-open");
          document.body.classList.toggle("sheet-open", !(open && tab.classList.contains("active")));
        }
        call("py_action", "tab", TAB_ORDER.indexOf(tab.dataset.tab));
      }));
    $("sheetClose").addEventListener("click", () => document.body.classList.remove("sheet-open"));
    // cliques gerados pelo Python (cena, painel, aviso) + segurar para repetir compra/preço
    let holdTimer = null, holdInterval = null, touchPending = null;
    const stopHold = () => { clearTimeout(holdTimer); clearInterval(holdInterval); holdTimer = holdInterval = null; };
    const REPEAT = ["buy10", "buy50", "buying", "price-up", "price-down"];
    document.addEventListener("pointerdown", e => {
      const btn = e.target.closest("[data-act]");
      if (!btn || btn.disabled) return;
      const act = btn.dataset.act, i = btn.dataset.i !== undefined ? +btn.dataset.i : -1;
      // No toque, botões das listas que rolam (estoque, equipe…) só valem ao soltar o dedo
      // sem arrastar: rolar a lista não compra nem muda preço sem querer.
      if (e.pointerType === "touch" && btn.closest(".bar-tab-panel, .mgmt-card")) {
        touchPending = { act, i, x: e.clientX, y: e.clientY, fired: false };
        if (REPEAT.includes(act)) holdTimer = setTimeout(() => {
          if (!touchPending) return;
          touchPending.fired = true;
          call("py_action", act, i);
          holdInterval = setInterval(() => call("py_action", act, i), 220);
        }, 450);
        return;
      }
      e.preventDefault();
      call("py_action", act, i);
      if (REPEAT.includes(act)) {
        holdTimer = setTimeout(() => { holdInterval = setInterval(() => call("py_action", act, i), 220); }, 450);
      }
    });
    document.addEventListener("pointermove", e => {
      if (touchPending && Math.hypot(e.clientX - touchPending.x, e.clientY - touchPending.y) > 10) {
        touchPending = null; stopHold();
      }
    });
    document.addEventListener("pointerup", e => {
      const t = touchPending; touchPending = null; stopHold();
      if (!t || t.fired) return;
      const btn = e.target.closest && e.target.closest("[data-act]");
      if (btn && !btn.disabled && btn.dataset.act === t.act &&
          (btn.dataset.i !== undefined ? +btn.dataset.i : -1) === t.i) call("py_action", t.act, t.i);
    });
    ["pointerleave", "pointercancel"].forEach(ev =>
      document.addEventListener(ev, () => { touchPending = null; stopHold(); }));
    const askReset = () => showModal("↻ Recomeçar do zero?",
      "Isso apaga todo o progresso do seu bar neste aparelho (dinheiro, equipe, melhorias, metas) e começa um bar novo.\n\nToque fora desta janela para cancelar.",
      "Apagar e recomeçar", "reset");
    $("barReset").addEventListener("click", askReset);
    $("barResetTop").addEventListener("click", askReset);
    $("modalBtn").addEventListener("click", () => {
      $("modalBackdrop").classList.add("hidden");
      if (modalAct) { const a = modalAct; modalAct = ""; call("py_action", a, -1); }
    });
    $("modalBackdrop").addEventListener("click", e => {
      // Fechamento do dia no celular: tocar em qualquer lugar abre o próximo dia
      if (modalAct === "next-day" && touchUi()) {
        if (performance.now() - modalShownAt > 500) $("modalBtn").click();  // ignora o toque que já vinha
        return;
      }
      if (e.target === $("modalBackdrop")) $("modalBackdrop").classList.add("hidden");
    });
    $("tutorialBtn").addEventListener("click", () => {
      $("tutorialBackdrop").classList.add("hidden");
      call("py_action", "tutorial-done", -1);
    });
    // Tutorial no celular: tocar em qualquer lugar abre o bar
    $("tutorialBackdrop").addEventListener("click", () => {
      if (touchUi() && !$("tutorialBackdrop").classList.contains("hidden")) $("tutorialBtn").click();
    });
    // Dia fechado no celular: tocar em qualquer lugar livre da tela abre o próximo dia
    document.addEventListener("click", e => {
      if (dayClosed && deskUi() && e.target.closest("#barScene") &&
          $("modalBackdrop").classList.contains("hidden") &&
          $("tutorialBackdrop").classList.contains("hidden") &&
          $("mgmtOverlay").classList.contains("hidden") &&
          !e.target.closest("button, a, [data-act]")) { call("py_action", "open-day", -1); return; }
      if (!dayClosed || !touchUi()) return;
      if (!$("modalBackdrop").classList.contains("hidden") ||
          !$("tutorialBackdrop").classList.contains("hidden") ||
          !$("mgmtOverlay").classList.contains("hidden")) return;
      if (e.target.closest("button, a, input, select, textarea, [data-act], .side-wrap, header")) return;
      call("py_action", "open-day", -1);
    });
    $("tutorialLink").addEventListener("click", e => {
      e.preventDefault();
      $("tutorialBackdrop").classList.remove("hidden");
    });
    const toggleMgmt = show => {
      const ov = $("mgmtOverlay");
      const open = show !== undefined ? show : ov.classList.contains("hidden");
      if (open && $("mgmtBody").dataset.html) $("mgmtBody").innerHTML = $("mgmtBody").dataset.html;
      ov.classList.toggle("hidden", !open);
    };
    $("barTitle").style.cursor = "pointer";
    $("barMoneyStat").style.cursor = "pointer";
    $("barTitle").addEventListener("click", () => toggleMgmt(true));
    $("barMoneyStat").addEventListener("click", () => toggleMgmt(true));
    $("mgmtClose").addEventListener("click", () => toggleMgmt(false));
    $("mgmtOverlay").addEventListener("click", e => { if (e.target === $("mgmtOverlay")) toggleMgmt(false); });
    const sndBtn = $("barSound");
    const paintSnd = () => sndBtn.textContent = soundOn ? "🔊" : "🔇";
    paintSnd();
    sndBtn.addEventListener("click", () => {
      soundOn = !soundOn; paintSnd(); playMusic();
      try { localStorage.setItem("bartycoon_python_sound", soundOn ? "on" : "off"); } catch (e) {}
      if (soundOn) playSound("coin");
    });
    function toggleFullscreen() {
      if (document.fullscreenElement) document.exitFullscreen();
      else if (document.documentElement.requestFullscreen) document.documentElement.requestFullscreen();
    }
    window.__btFullscreen = toggleFullscreen;
    if (!document.documentElement.requestFullscreen) $("barFullscreen").hidden = true;  // iPhone não tem tela cheia
    $("barFullscreen").addEventListener("click", toggleFullscreen);
    $("barOpenDay").addEventListener("click", () => call("py_action", "open-day", -1));
    const showHelp = () => {
      showModal("⌨ Atalhos de teclado",
        "S ou Espaço — servir o próximo (mais impaciente, selo 1º)\n" +
        "B — servir em lote (3 mais urgentes)\n" +
        "A / D — escolher cliente anterior / próximo\n" +
        "Enter — servir o cliente escolhido\n" +
        "L — limpar o bar\nP — pausar / continuar\n" +
        "1, 2, 3, 5 ou + / − — velocidade do jogo\n" +
        "V — tela cheia\n" +
        "N — abrir o próximo dia (só após o fechamento, às 2h)\n" +
        "H — happy hour (R$ 80, enche a casa por 2h de jogo)\n" +
        "G — resgatar todos os prêmios esperando (metas + concursos)\n" +
        "Q / W — aba anterior / próxima\n" +
        "E — Estoque · F — Equipe (funcionários)\n" +
        "M — Melhorias · R — Produção · T — Metas · C — Concursos\n" +
        "0 — reiniciar o bar do zero (com confirmação)\n? — esta ajuda\n\n" +
        "O mouse e o toque continuam funcionando em todos os botões.",
        "Entendi", "");
    };
    $("barHelp").addEventListener("click", showHelp);
    document.addEventListener("keydown", e => {
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      const tag = (e.target && e.target.tagName) || "";
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      if (!$("tutorialBackdrop").classList.contains("hidden")) {
        if (e.key === "Enter" || e.key === " ") { e.preventDefault(); $("tutorialBtn").click(); }
        return;
      }
      if (!$("modalBackdrop").classList.contains("hidden")) {
        if (e.key === "Enter" || e.key === " " ||
            ((e.key === "n" || e.key === "N") && modalAct === "next-day")) {
          e.preventDefault(); $("modalBtn").click();
        }
        return;
      }
      if (e.key === "Escape") { toggleMgmt(false); return; }
      if (e.key === "?") {
        showHelp();
        return;
      }
      if (e.key === "0") { askReset(); return; }
      if (e.key === " " || e.key === "Enter") e.preventDefault();
      call("py_key", e.key);
    });
    document.addEventListener("visibilitychange", () => { lastTick = performance.now(); });
  }

  async function boot() {
    try {
      setLoad(15, "Baixando o interpretador Python (Pyodide)…");
      const pyodide = await loadPyodide({
        indexURL: "https://cdn.jsdelivr.net/pyodide/v0.27.7/full/"
      });
      setLoad(65, "Python carregado! Lendo os módulos do jogo…");
      await Promise.all(MODULES.map(async name => {
        const resp = await fetch(name + ".py", { cache: "no-cache" });
        if (!resp.ok) throw new Error(name + ".py não encontrado (" + resp.status + ")");
        pyodide.FS.writeFile(name + ".py", await resp.text());
      }));
      const game = pyodide.pyimport("game");
      py = {
        py_init: game.py_init, py_tick: game.py_tick,
        py_action: game.py_action, py_key: game.py_key
      };
      setLoad(90, "Abrindo as portas do bar…");
      let save = "";
      try { save = localStorage.getItem(SAVE_KEY) || ""; } catch (e) {}
      bindUi();
      apply(py.py_init(save, Date.now()));
      setLoad(100, "Bar aberto! 🍻");
      setTimeout(() => { $("loading").style.display = "none"; }, 250);
      lastTick = performance.now();
      setInterval(tickLoop, 250);
    } catch (err) {
      console.error(err);
      loadError(err);
    }
  }
  boot();
})();
