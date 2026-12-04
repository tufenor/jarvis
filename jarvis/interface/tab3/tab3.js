(function () {
  "use strict";

  // ---- estado -----------------------------------------------------------------
  var CASAS = [{ id: "casa1", nome: "Casa Principal" }];
  var casaAtual = 0;
  var temaHacker = false;
  var moneyCarregado = false;
  var jarvisUrl = location.origin; // ex: http://192.168.0.6:8080
  var tempQuarto = null;
  var tempCochabamba = null;

  // ---- util -------------------------------------------------------------------
  var $ = function (id) { return document.getElementById(id); };

  function relogio() {
    var n = new Date();
    $("hora").textContent = n.toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" });
  }
  relogio();
  setInterval(relogio, 10000);

  function pedir(url, feito) {
    var x = new XMLHttpRequest();
    x.open("GET", url, true);
    x.onreadystatechange = function () {
      if (x.readyState !== 4) return;
      var j = null;
      try { j = JSON.parse(x.responseText); } catch (e) { }
      feito(x.status < 400 ? null : new Error("HTTP " + x.status), j);
    };
    x.send();
  }

  // ---- NAVEGAÇÃO --------------------------------------------------------------
  var TELAS = ["home", "money", "anon", "config"];

  function irPara(nome) {
    TELAS.forEach(function (t) {
      var el = $("t-" + t);
      if (el) el.classList.toggle("vis", t === nome);
    });
    document.querySelectorAll("#nav button").forEach(function (b) {
      b.classList.toggle("ativo", b.dataset.tela === nome);
    });
    if (nome === "money") abrirMoney();
    if (nome === "anon") iniciarAnon();
  }

  document.querySelectorAll("#nav button").forEach(function (b) {
    b.addEventListener("click", function () { irPara(b.dataset.tela); });
  });

  // ---- CASA SELECTOR ----------------------------------------------------------
  var casaSel = $("casa-sel");
  CASAS.forEach(function (c, i) {
    var opt = document.createElement("option");
    opt.value = i;
    opt.textContent = c.nome;
    casaSel.appendChild(opt);
  });
  casaSel.addEventListener("change", function () {
    casaAtual = Number(this.value);
  });

  // ---- TEMPERATURA ------------------------------------------------------------
  function buscarTemp() {
    // Temperatura do quarto via /api/estado (placa ESP32)
    pedir(jarvisUrl + "/api/estado", function (err, j) {
      if (!err && j && j.placa) {
        var t = j.placa.temperatura;
        $("temp-quarto").textContent = (t !== null && t !== undefined) ? Math.round(t) + "°C" : "--";
        tempQuarto = t;
      }
    });
    // Temperatura de Cochabamba via OpenMeteo (sem auth, grátis)
    // Lat: -17.39, Lon: -66.16
    pedir("https://api.open-meteo.com/v1/forecast?latitude=-17.39&longitude=-66.16&current_weather=true", function (err, j) {
      if (!err && j && j.current_weather) {
        var t = j.current_weather.temperature;
        $("temp-cba").textContent = (t !== null && t !== undefined) ? Math.round(t) + "°C" : "--";
        tempCochabamba = t;
      }
    });
  }
  buscarTemp();
  setInterval(buscarTemp, 60000);

  // ---- PLANTA - luzes via JARVIS API -----------------------------------------
  var ACOES_PLACA = {
    "Q1": "ligar_led", "Q2": "ligar_led", "Q3": "ligar_led",
    "sala": "ligar_led", "cozinha": "ligar_led"
  };

  document.querySelectorAll(".room").forEach(function (g) {
    g.addEventListener("click", function () {
      var room = g.dataset.room;
      var acao = ACOES_PLACA[room];
      if (!acao) return;
      var x = new XMLHttpRequest();
      x.open("POST", jarvisUrl + "/api/acao/" + acao, true);
      x.send();
      g.classList.toggle("on");
    });
  });

  // Status inicial dos dispositivos JARVIS
  function atualizarStatus() {
    pedir(jarvisUrl + "/api/estado", function (err, j) {
      var chips = $("status-chips");
      chips.innerHTML = "";
      function chip(txt, cls) {
        var d = document.createElement("div");
        d.className = "chip " + (cls || "");
        d.textContent = txt;
        chips.appendChild(d);
      }
      if (err) { chip("JARVIS OFFLINE", "err"); return; }
      if (!j) return;
      chip("JARVIS " + (j.agente && j.agente.estado ? j.agente.estado.toUpperCase() : "?"), "ok");
      var p = j.placa || {};
      chip("PLACA " + (p.online ? "OK" : "OFF"), p.online ? "ok" : "err");
      var c = j.cerebro || {};
      chip("CÉREBRO " + (c.online ? (c.nome || "OK").toUpperCase() : "OFF"), c.online ? "ok" : "warn");
    });
  }
  atualizarStatus();
  setInterval(atualizarStatus, 10000);

  // ---- MONEY ------------------------------------------------------------------
  function abrirMoney() {
    if (moneyCarregado) return;
    moneyCarregado = true;
    var frame = $("money-frame");
    var sem = $("money-sem");
    if (frame) {
      frame.src = jarvisUrl + "/money/";
      frame.style.display = "block";
      if (sem) sem.style.display = "none";
    }
  }

  // ---- ANÔNIMOS / HACKER ------------------------------------------------------
  var TOOLS_REPO = [
    { nome: "nmap", url: "https://github.com/nmap/nmap", desc: "Scanner de rede" },
    { nome: "hashcat", url: "https://github.com/hashcat/hashcat", desc: "Quebra de hash" },
    { nome: "sqlmap", url: "https://github.com/sqlmapproject/sqlmap", desc: "SQL injection" },
    { nome: "hydra", url: "https://github.com/vanhauser-thc/thc-hydra", desc: "Brute-force" },
  ];
  var BOOT_LINES = [
    "> JARVIS OS — MODULO ANONIMOS v2.0",
    "> Inicializando subsistemas de rede...",
    "> [OK] Gateway: " + (jarvisUrl || "192.168.0.6:8080"),
    "> [OK] Protocolo: HTTP/local",
    "> [OK] Hacker Lab: ATIVO",
    "> Carregando skills instalados...",
    "> Acesso liberado. Use com responsabilidade._",
  ];
  var SKILLS_PADRAO = [
    { nome: "sistema/skill.py", tag: "py", ok: true },
    { nome: "tela/skill.py", tag: "py", ok: true },
    { nome: "cerebro.py", tag: "py", ok: true },
    { nome: "ouvinte.py", tag: "py", ok: true },
    { nome: "agente.py", tag: "py", ok: true },
  ];

  var anonIniciado = false;
  function iniciarAnon() {
    if (anonIniciado) return;
    anonIniciado = true;
    iniciarMatrix();
    bootTerminal();
    renderSkills();
    renderTools(TOOLS_REPO);
  }

  function iniciarMatrix() {
    var c = $("matrix-canvas");
    if (!c || !c.getContext) return;
    var ctx = c.getContext("2d");
    c.width = c.offsetWidth || 320;
    c.height = c.offsetHeight || 500;
    var cols = Math.floor(c.width / 13);
    var drops = [];
    var i;
    for (i = 0; i < cols; i++) drops[i] = Math.floor(Math.random() * c.height / 14);
    var CHARS = "01アイウエオカキクケコ10110100";
    function draw() {
      ctx.fillStyle = "rgba(0,0,0,0.05)";
      ctx.fillRect(0, 0, c.width, c.height);
      ctx.fillStyle = "#00ff41";
      ctx.font = "12px monospace";
      for (var j = 0; j < drops.length; j++) {
        ctx.fillText(CHARS.charAt(Math.floor(Math.random() * CHARS.length)), j * 13, drops[j] * 14);
        if (drops[j] * 14 > c.height && Math.random() > 0.975) drops[j] = 0;
        drops[j]++;
      }
    }
    setInterval(draw, 55);
  }

  function bootTerminal() {
    var el = $("hk-term");
    if (!el) return;
    el.textContent = "";
    var idx = 0;
    function next() {
      if (idx >= BOOT_LINES.length) return;
      el.textContent += BOOT_LINES[idx] + "\n";
      el.scrollTop = el.scrollHeight;
      idx++;
      setTimeout(next, 180);
    }
    setTimeout(next, 300);
  }

  function renderSkills() {
    var cont = $("hk-skills-list");
    if (!cont) return;
    cont.innerHTML = "";
    pedir(jarvisUrl + "/api/estado", function (err, j) {
      var lista = SKILLS_PADRAO.slice();
      if (!err && j && j.skills) {
        lista = j.skills.map(function (s) { return { nome: s, tag: "py", ok: true }; });
      }
      lista.forEach(function (s) {
        var d = document.createElement("div");
        d.className = "hk-skill";
        d.innerHTML = '<span class="hk-skill-name">' + s.nome + '</span>'
          + '<span class="hk-skill-tag ' + (s.ok ? "ok" : "py") + '">' + s.tag + '</span>';
        cont.appendChild(d);
      });
    });
  }

  function renderTools(lista) {
    var cont = $("tools-list");
    if (!cont) return;
    cont.innerHTML = "";
    lista.forEach(function (t) {
      var row = document.createElement("div");
      row.className = "tool-item";
      row.innerHTML = '<span class="tn">' + t.nome + ' <small style="opacity:.5">— ' + t.desc + '</small></span>'
        + '<button class="tb">INSTALAR</button>';
      row.querySelector(".tb").addEventListener("click", function () { instalarTool(t.nome, t.url); });
      cont.appendChild(row);
    });
  }

  $("mask-btn").addEventListener("click", function () {
    temaHacker = !temaHacker;
    document.body.classList.toggle("hacker", temaHacker);
    $("anon-label").textContent = temaHacker ? "◈ MODO ANONIMO ATIVO" : "◈ ANONYMOUS COLLECTIVE";
    $("anon-status").textContent = temaHacker ? "SISTEMA EM MODO HACKER" : "TOQUE PARA ATIVAR MODO HACKER";
  });

  function logTool(msg) {
    var el = $("tool-log");
    if (!el) return;
    el.textContent += msg + "\n";
    el.scrollTop = el.scrollHeight;
  }

  function instalarTool(nome, url) {
    logTool("[" + new Date().toLocaleTimeString("pt-BR") + "] > " + nome);
    var x = new XMLHttpRequest();
    x.open("POST", jarvisUrl + "/api/comando", true);
    x.setRequestHeader("Content-Type", "application/json");
    x.onreadystatechange = function () {
      if (x.readyState !== 4) return;
      logTool(x.status < 400 ? "[OK] Comando enviado ao JARVIS" : "[WARN] JARVIS offline: " + url);
    };
    x.send(JSON.stringify({ texto: "instalar ferramenta: " + nome + " de " + url }));
  }

  $("btn-add-tool").addEventListener("click", function () {
    var url = $("tool-url").value.trim();
    if (!url) return;
    var nome = url.split("/").filter(Boolean).pop() || "tool";
    TOOLS_REPO.push({ nome: nome, url: url, desc: "custom" });
    renderTools(TOOLS_REPO);
    logTool("> Adicionado: " + nome);
    $("tool-url").value = "";
  });

  // ---- CONFIG -----------------------------------------------------------------
  $("btn-salvar-cfg").addEventListener("click", function () {
    var urlJarvis = $("cfg-jarvis-url").value.trim();
    if (urlJarvis) {
      jarvisUrl = urlJarvis.replace(/\/$/, "");
      localStorage.setItem("tab3-jarvis-url", jarvisUrl);
      atualizarStatus();
      buscarTemp();
    }
    var nomeCasa = $("cfg-casa-nome").value.trim();
    if (nomeCasa) {
      CASAS[casaAtual].nome = nomeCasa;
      casaSel.options[casaAtual].textContent = nomeCasa;
      localStorage.setItem("tab3-casas", JSON.stringify(CASAS));
    }
    $("cfg-status").textContent = "Salvo ✓";
    setTimeout(function () { $("cfg-status").textContent = ""; }, 2000);
  });

  $("btn-add-casa").addEventListener("click", function () {
    var nome = $("cfg-casa-nome").value.trim() || ("Casa " + (CASAS.length + 1));
    CASAS.push({ id: "casa" + CASAS.length, nome: nome });
    var opt = document.createElement("option");
    opt.value = CASAS.length - 1;
    opt.textContent = nome;
    casaSel.appendChild(opt);
    localStorage.setItem("tab3-casas", JSON.stringify(CASAS));
    $("cfg-status").textContent = "Casa adicionada ✓";
    setTimeout(function () { $("cfg-status").textContent = ""; }, 2000);
  });

  // ---- persistência cfg -------------------------------------------------------
  (function () {
    var urlSalvo = localStorage.getItem("tab3-jarvis-url");
    if (urlSalvo) { jarvisUrl = urlSalvo; $("cfg-jarvis-url").value = urlSalvo; }
    var casasSalvas = localStorage.getItem("tab3-casas");
    if (casasSalvas) {
      try {
        var cs = JSON.parse(casasSalvas);
        CASAS.length = 0;
        cs.forEach(function (c) { CASAS.push(c); });
        casaSel.innerHTML = "";
        CASAS.forEach(function (c, i) {
          var opt = document.createElement("option");
          opt.value = i; opt.textContent = c.nome;
          casaSel.appendChild(opt);
        });
      } catch (e) { }
    }
  })();

  // início
  irPara("home");
})();
