(function () {
  "use strict";

  // Money AI pelo proxy do próprio JARVIS (jarvis/money_proxy.py). Vazio = não conectado.
  var MONEY_URL = "/money/";

  var $ = function (id) { return document.getElementById(id); };
  var NOMES_ESTADO = {
    repouso: "REPOUSO", ouvindo: "OUVINDO", pensando: "PENSANDO",
    executando: "EXECUTANDO", respondendo: "RESPONDENDO", erro: "ERRO"
  };

  var socket = null;
  var tentativas = 0;
  var conectado = false;
  var ultimo = null;
  var avisoTimer = null;
  var climaFora = null;
  var ultimaAtividade = "";

  // ---- relógio e telas ------------------------------------------------------

  var DIAS = ["domingo", "segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado"];
  var MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
    "agosto", "setembro", "outubro", "novembro", "dezembro"];

  function d2(n) { return (n < 10 ? "0" : "") + n; }

  function esconder(el, sim) {
    if (sim) el.setAttribute("hidden", "");
    else el.removeAttribute("hidden");
  }

  function relogio() {
    var agora = new Date();
    var hm = d2(agora.getHours()) + ":" + d2(agora.getMinutes());
    $("hora").textContent = hm;
    $("relogio").textContent = hm;
    $("central-hora").textContent = hm + ":" + d2(agora.getSeconds());
    var dia = DIAS[agora.getDay()];
    $("data-hoje").textContent = dia.charAt(0).toUpperCase() + dia.slice(1) + ", " + agora.getDate() + " de " + MESES[agora.getMonth()];
    $("central-data").textContent = $("data-hoje").textContent;
    var h = agora.getHours();
    $("saudacao").textContent = h < 5 ? "Boa madrugada" : h < 12 ? "Bom dia" : h < 18 ? "Boa tarde" : "Boa noite";
  }
  relogio();
  setInterval(relogio, 1000);

  function irPara(nome) {
    ["inicio", "luz", "clima", "midia", "seguranca", "mais", "voz", "money", "sistema"].forEach(function (t) {
      esconder($("t-" + t), t !== nome);
    });
    todos(".menu button").forEach(function (b) {
      var ativo = b.dataset.tela === nome;
      b.className = b.className.replace(/\s*ativo/g, "") + (ativo ? " ativo" : "");
      b.setAttribute("aria-current", ativo ? "page" : "false");
    });
    if (nome === "sistema") document.body.setAttribute("data-tema", "anon");
    else document.body.removeAttribute("data-tema");
    if (nome === "money") abrirMoney();
    if (nome === "voz") carregarMics();
    if (nome === "midia") midiaAbrir();
    if (nome !== "midia") midiaFecharPlayer();
  }
  todos("[data-ir]").forEach(function (b) {
    b.addEventListener("click", function () { irPara(b.dataset.ir); });
  });
  todos(".menu button").forEach(function (b) {
    b.addEventListener("click", function () { irPara(b.dataset.tela); });
  });

  // ---- avisos e chamadas ao servidor ----------------------------------------

  function aviso(texto, tipo) {
    var el = $("aviso");
    el.textContent = texto;
    el.dataset.tipo = tipo || "";
    esconder(el, false);
    clearTimeout(avisoTimer);
    avisoTimer = setTimeout(function () { esconder(el, true); }, 4000);
  }

  // Requisição sem Promise nem fetch (WebView antigo do Tab 3 não tem).
  function pedir(metodo, url, corpo, feito) {
    var x = new XMLHttpRequest();
    x.open(metodo, url, true);
    if (corpo) x.setRequestHeader("Content-Type", "application/json");
    x.onreadystatechange = function () {
      if (x.readyState !== 4) return;
      var j = {};
      try { j = JSON.parse(x.responseText) || {}; } catch (e) { j = {}; }
      if (x.status >= 200 && x.status < 300) { feito(null, j); return; }
      var msg = j.erro || j.detail || ("HTTP " + x.status);
      if (j.motivo) msg += " (" + j.motivo + ")";
      feito(new Error(msg), j);
    };
    x.send(corpo ? JSON.stringify(corpo) : null);
  }

  // Botão ocupado enquanto o servidor responde; falha vira aviso com o motivo.
  function acao(botao, metodo, url, corpo, okTexto) {
    botao.setAttribute("aria-busy", "true");
    botao.dataset.falhou = "false";
    pedir(metodo, url, corpo, function (e) {
      botao.removeAttribute("aria-busy");
      if (e) {
        botao.dataset.falhou = "true";
        aviso("Não deu certo: " + e.message, "erro");
      } else {
        aviso(okTexto, "ok");
      }
    });
  }

  function todos(seletor) {
    return Array.prototype.slice.call(document.querySelectorAll(seletor));
  }

  // ---- conexão ----------------------------------------------------------------

  function caiu() {
    conectado = false;
    chip("chip-servidor", false, "PC");
    dispositivo("servidor", false, "RECONECTANDO");
    aplicarMotivos();
  }

  function sondar() {
    pedir("GET", "/api/estado", null, function (e, j) {
      if (e) {
        caiu();
      } else {
        tentativas = 0;
        conectado = true;
        render(j);
      }
      setTimeout(sondar, 2000);
    });
  }

  function conectar() {
    if (typeof WebSocket === "undefined") { sondar(); return; }
    var proto = location.protocol === "https:" ? "wss:" : "ws:";
    socket = new WebSocket(proto + "//" + location.host + "/ws");
    socket.onopen = function () {
      tentativas = 0;
      conectado = true;
      if (ultimo) render(ultimo);
      else aplicarMotivos();
    };
    socket.onmessage = function (ev) {
      var msg;
      try { msg = JSON.parse(ev.data); } catch (e) { return; }
      if (msg.tipo === "estado") render(msg);
    };
    socket.onclose = function () {
      caiu();
      var espera = Math.min(10000, 500 * Math.pow(2, tentativas++));
      setTimeout(conectar, espera);
    };
  }

  // ---- render ---------------------------------------------------------------

  function chip(id, ok, texto) {
    var el = $(id);
    el.dataset.ok = ok ? "true" : "false";
    el.textContent = texto;
  }

  function dispositivo(nome, estado, texto) {
    var li = document.querySelector('[data-disp="' + nome + '"]');
    if (!li) return;
    li.dataset.ok = estado;
    li.querySelector("span").textContent = texto;
  }

  function duracao(s) {
    var h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), seg = s % 60;
    return d2(h) + ":" + d2(m) + ":" + d2(seg);
  }

  function horaCurta(iso) {
    return iso ? iso.slice(11, 19) : "--";
  }

  function numero(v, casas) {
    return v === null || v === undefined ? "--" : Number(v).toFixed(casas);
  }

  function barra(nome, valor) {
    $("v-" + nome).textContent = valor === null || valor === undefined ? "--" : Math.round(valor) + "%";
    var b = $("b-" + nome);
    b.style.width = (valor || 0) + "%";
    b.dataset.nivel = valor >= 85 ? "atencao" : "";
  }

  function render(r) {
    ultimo = r;
    var a = r.agente, p = r.placa, s = r.sistema, rec = r.recursos || {};
    var ouvindoOk = !!(rec.voz && rec.microfone);

    var nomeEstado = a.estado || "repouso";
    document.body.dataset.estado = nomeEstado;
    $("estado").textContent = NOMES_ESTADO[nomeEstado] || nomeEstado.toUpperCase();
    $("detalhe").textContent = a.detalhe || (nomeEstado === "repouso" ? "Toque para falar" : "");
    $("rotulo-fala").textContent = a.falante || "VOCÊ";
    $("ultima-fala").textContent = a.ultima_fala || "—";
    $("ultima-resposta").textContent = a.ultima_resposta || "—";
    $("anon-resp").textContent = a.ultima_resposta ? "> " + a.ultima_resposta : "";
    $("versao").textContent = rec.voz ? " · VOZ ATIVA" : " · MODO TEXTO";

    chip("chip-servidor", conectado, "PC");
    chip("chip-placa", !!p.online, "CASA");
    chip("chip-voz", ouvindoOk, "VOZ");

    $("v-temp").textContent = p.online ? numero(p.temperatura, 0) : "--";
    $("v-umid").textContent = p.online ? numero(p.umidade, 0) : "--";
    $("v-mov").textContent = !p.online ? "--" : (p.movimento ? "SIM" : "NÃO");
    $("v-led").textContent = !p.online ? "--" : (p.led ? "ACESA" : "APAGADA");
    $("v-led-casa").textContent = !p.online ? "PLACA OFFLINE" : (p.led ? "ACESA" : "APAGADA");
    $("c-temp").textContent = p.online ? numero(p.temperatura, 1) + " °C" : "--";
    $("c-umid").textContent = p.online ? numero(p.umidade, 0) + " %" : "--";
    $("c-mov").textContent = !p.online ? "--" : (p.movimento ? "SIM" : "NÃO");

    barra("cpu", s.cpu);
    barra("mem", s.memoria);
    $("v-energia").textContent = s.agente_energia === null || s.agente_energia === undefined
      ? "--" : (s.agente_energia ? "ONLINE" : "OFFLINE");
    $("v-uptime").textContent = duracao(s.ligado_ha_s || 0);
    $("v-contato").textContent = horaCurta(p.ultimo_contato);
    $("v-vozes").textContent = r.vozes && r.vozes.length ? r.vozes.join(", ") : "nenhuma";

    dispositivo("servidor", conectado, conectado ? "ONLINE" : "RECONECTANDO");
    dispositivo("placa", !!p.online, p.online ? "ONLINE" : "OFFLINE");
    dispositivo("cerebro", !!r.cerebro.online, r.cerebro.online ? String(r.cerebro.nome || "ONLINE").toUpperCase() : "OFFLINE");
    dispositivo("microfone", !!rec.microfone, rec.microfone ? "ABERTO" : "DESLIGADO");
    var alexa = (r.integracoes || {}).alexa || {};
    $("c-alexa").textContent = !alexa.configurada ? "—" : (alexa.conectada ? "ON" : "OFF");
    if (!alexa.configurada) dispositivo("alexa", false, "NÃO CONFIGURADA");
    else if (alexa.conectada) dispositivo("alexa", true, "CONECTADA");
    else dispositivo("alexa", "parcial", "SEM CONEXÃO");
    dispositivo("money", MONEY_URL ? "parcial" : false, MONEY_URL ? "CONFIGURADO" : "NÃO CONECTADO");

    espelhar();
    renderAlertas(r.alertas || []);
    renderLog(r.atividade || []);
    aplicarMotivos();
  }

  function renderAlertas(lista) {
    var ul = $("alertas");
    ul.textContent = "";
    $("n-alertas").textContent = lista.length;
    if (!lista.length) {
      var vazio = document.createElement("li");
      vazio.className = "vazio";
      vazio.textContent = "Nenhum alerta";
      ul.appendChild(vazio);
      return;
    }
    lista.forEach(function (al) {
      var li = document.createElement("li");
      li.dataset.nivel = al.nivel;
      li.textContent = al.texto;
      ul.appendChild(li);
    });
  }

  function renderLog(itens) {
    var chave = itens.length ? itens[0].quando + itens[0].texto + itens.length : "";
    if (chave === ultimaAtividade) return;
    ultimaAtividade = chave;
    var ol = $("log");
    ol.textContent = "";
    itens.forEach(function (it) {
      var li = document.createElement("li");
      [["hora", horaCurta(it.quando)], ["tipo", it.tipo], ["txt", it.texto]].forEach(function (c) {
        var sp = document.createElement("span");
        sp.className = c[0];
        sp.textContent = c[1];
        li.appendChild(sp);
      });
      ol.appendChild(li);
    });
  }

  // ---- habilitar só o que funciona, com o motivo na tela ----------------------

  function motivoPara(botao, motivo) {
    botao.disabled = !!motivo;
    botao.title = motivo || "";
  }

  function mostrarMotivo(id, motivo) {
    var el = $(id);
    el.textContent = motivo || "";
    esconder(el, !motivo);
  }

  function aplicarMotivos() {
    var r = ultimo || {};
    var rec = r.recursos || {}, p = r.placa || {}, c = r.cerebro || {};
    var semConexao = !conectado ? "sem conexão com o servidor do JARVIS" : "";

    var motivoLuz = semConexao
      || (!rec.luz ? "luz desligada na configuração do JARVIS"
        : (!p.online ? "placa ESP32 offline: " + (p.erro || "sem resposta") : ""));
    todos("[data-acao]").forEach(function (b) { motivoPara(b, motivoLuz); });
    mostrarMotivo("motivo-luz", motivoLuz);

    // OUVIR depende só do microfone: o backend (_escutar) exige apenas o ouvinte.
    var motivoVoz = semConexao
      || (!rec.microfone ? "microfone não está aberto no PC" : "");
    motivoPara($("btn-ouvir"), motivoVoz);
    $("orbe").dataset.motivo = motivoVoz || "";
    mostrarMotivo("motivo-voz", motivoVoz);

    var motivoCmd = semConexao
      || (r.cerebro && !c.online ? "cérebro offline: " + (c.motivo || "sem motivo informado") : "");
    motivoPara($("btn-enviar"), motivoCmd);
    todos("[data-comando]").forEach(function (b) { motivoPara(b, motivoCmd); });
    $("entrada").disabled = !!motivoCmd;
    mostrarMotivo("motivo-comando", motivoCmd);

    motivoPara($("btn-parar"), semConexao);
  }

  // ---- ações ------------------------------------------------------------------

  todos("[data-acao]").forEach(function (b) {
    b.addEventListener("click", function () {
      if (b.disabled) return;
      acao(b, "POST", "/api/acao/" + b.dataset.acao, null, b.textContent.replace(/\s+/g, " ") + ": enviado");
    });
  });

  $("orbe").addEventListener("click", function () {
    var motivo = this.dataset.motivo;
    if (motivo) { aviso("Voz indisponível: " + motivo, "erro"); return; }
    acao(this, "POST", "/api/escutar", null, "Ouvindo… pode falar");
  });

  // ---- configurações de voz: microfone ------------------------------------------

  function carregarMics() {
    pedir("GET", "/api/audio/microfones", null, function (e, j) {
      var ul = $("lista-mics");
      ul.textContent = "";
      if (e) {
        var li = document.createElement("li");
        li.className = "vazio";
        li.textContent = "Indisponível: " + e.message;
        ul.appendChild(li);
        return;
      }
      var nomes = (j.microfones || []).slice();
      if (nomes.length > 1) nomes.push("multi");
      if (!nomes.length) {
        var v = document.createElement("li");
        v.className = "vazio";
        v.textContent = "Nenhum microfone encontrado no PC";
        ul.appendChild(v);
      }
      nomes.forEach(function (nome) {
        var li = document.createElement("li");
        var b = document.createElement("button");
        b.type = "button";
        b.textContent = nome === "multi" ? "Todos os microfones (automático)" : nome;
        var ativo = nome === "multi" ? j.modo === "multi" : (j.modo !== "multi" && j.selecionado === nome);
        b.dataset.ativo = ativo ? "true" : "false";
        b.addEventListener("click", function () {
          acao(b, "POST", "/api/audio/microfone", { nome: nome }, "Microfone alterado");
          setTimeout(carregarMics, 800);
        });
        li.appendChild(b);
        ul.appendChild(li);
      });
    });
  }

  // ---- clima ------------------------------------------------------------------------

  var ICONES = {
    sol: '<svg viewBox="0 0 64 64"><circle cx="32" cy="32" r="12" fill="#ffb648"/><g stroke="#ffb648" stroke-width="4" stroke-linecap="round"><path d="M32 6v7M32 51v7M6 32h7M51 32h7M13.6 13.6l5 5M45.4 45.4l5 5M13.6 50.4l5-5M45.4 18.6l5-5"/></g></svg>',
    lua: '<svg viewBox="0 0 64 64"><path d="M40 10a22 22 0 1 0 14 34A18 18 0 0 1 40 10z" fill="#c9d4e2"/></svg>',
    parcial: '<svg viewBox="0 0 64 64"><circle cx="24" cy="24" r="10" fill="#ffb648"/><path d="M22 50h26a10 10 0 0 0 0-20 14 14 0 0 0-27 4 8 8 0 0 0 1 16z" fill="#c9d4e2"/></svg>',
    nuvem: '<svg viewBox="0 0 64 64"><path d="M18 48h30a11 11 0 0 0 0-22 15 15 0 0 0-29 4 9 9 0 0 0-1 18z" fill="#c9d4e2"/></svg>',
    chuva: '<svg viewBox="0 0 64 64"><path d="M18 40h30a11 11 0 0 0 0-22 15 15 0 0 0-29 4 9 9 0 0 0-1 18z" fill="#c9d4e2"/><g stroke="#3fa9e6" stroke-width="4" stroke-linecap="round"><path d="M22 46l-3 8M33 46l-3 8M44 46l-3 8"/></g></svg>',
    tempestade: '<svg viewBox="0 0 64 64"><path d="M18 38h30a11 11 0 0 0 0-22 15 15 0 0 0-29 4 9 9 0 0 0-1 18z" fill="#9fb0c4"/><path d="M34 40l-8 12h7l-3 10 10-14h-7l3-8z" fill="#ffb648"/></svg>',
    neblina: '<svg viewBox="0 0 64 64"><g stroke="#c9d4e2" stroke-width="4" stroke-linecap="round"><path d="M12 24h40M8 34h44M14 44h36"/></g></svg>'
  };

  function iconeClima(codigo, dia) {
    if (codigo === 0 || codigo === 1) return dia === false ? ICONES.lua : ICONES.sol;
    if (codigo === 2) return ICONES.parcial;
    if (codigo === 3) return ICONES.nuvem;
    if (codigo === 45 || codigo === 48) return ICONES.neblina;
    if (codigo >= 95) return ICONES.tempestade;
    if (codigo >= 51) return ICONES.chuva;
    return ICONES.nuvem;
  }

  function carregarClima() {
    pedir("GET", "/api/clima", null, function (e, j) {
      if (e) {
        $("clima-cond").textContent = "Clima indisponível";
        $("clima-local").textContent = e.message;
        $("clima-extra").textContent = "";
        return;
      }
      $("clima-icone").innerHTML = iconeClima(j.codigo, j.dia);
      $("clima-temp").textContent = Math.round(j.temperatura) + "°";
      $("clima-cond").textContent = j.condicao || "";
      $("clima-local").textContent = j.cidade || "";
      $("clima-extra").textContent = "Mín " + Math.round(j.minima) + "° · Máx " + Math.round(j.maxima) +
        "° · Umidade " + Math.round(j.umidade) + "%";
      $("g-icone").innerHTML = iconeClima(j.codigo, j.dia);
      $("g-temp").textContent = Math.round(j.temperatura) + "°";
      $("g-cond").textContent = j.condicao || "";
      $("g-local").textContent = j.cidade || "";
      $("g-minmax").textContent = Math.round(j.minima) + "° / " + Math.round(j.maxima) + "°";
      $("g-umid").textContent = Math.round(j.umidade) + "%";
      $("g-vento").textContent = Math.round(j.vento || 0) + " km/h";
      climaFora = j.temperatura;
      espelhar();
      if ($("c-temp-fora")) $("c-temp-fora").textContent = Math.round(j.temperatura) + "°";
      if (!$("cidade").value && j.cidade_fixa) $("cidade").value = j.cidade_fixa;
    });
  }

  $("form-anon").addEventListener("submit", function (ev) {
    ev.preventDefault();
    var campo = $("entrada-anon");
    var texto = campo.value.replace(/^\s+|\s+$/g, "");
    if (!texto) return;
    campo.value = "";
    $("anon-resp").textContent = "> enviando: " + texto;
    acao(campo, "POST", "/api/comando", { texto: texto }, "Comando enviado");
  });

  $("form-cidade").addEventListener("submit", function (ev) {
    ev.preventDefault();
    var botao = this.querySelector("button");
    acao(botao, "POST", "/api/clima/cidade", { cidade: $("cidade").value.replace(/^\s+|\s+$/g, "") }, "Cidade do clima salva");
    setTimeout(carregarClima, 1500);
  });

  $("btn-ouvir").addEventListener("click", function () {
    if (this.disabled) return;
    acao(this, "POST", "/api/escutar", null, "Ouvindo");
  });

  $("btn-parar").addEventListener("click", function () {
    if (this.disabled) return;
    acao(this, "POST", "/api/cancelar", null, "Escuta cancelada");
  });

  function enviarComando(texto, botao) {
    acao(botao, "POST", "/api/comando", { texto: texto }, "Comando enviado");
  }

  $("form-comando").addEventListener("submit", function (ev) {
    ev.preventDefault();
    var entrada = $("entrada");
    var texto = entrada.value.replace(/^\s+|\s+$/g, "");
    if (!texto || $("btn-enviar").disabled) return;
    entrada.value = "";
    enviarComando(texto, $("btn-enviar"));
  });

  todos("[data-comando]").forEach(function (b) {
    b.addEventListener("click", function () {
      if (b.disabled) return;
      enviarComando(b.dataset.comando, b);
    });
  });

  // ---- Money AI ---------------------------------------------------------------

  var frameCarregado = false;
  function abrirMoney() {
    if (!MONEY_URL) {
      esconder($("money-sem"), false);
      esconder($("money-frame"), true);
      $("money-motivo").textContent = "O endereço da versão web do Money AI ainda não foi configurado.";
      return;
    }
    esconder($("money-sem"), true);
    esconder($("money-frame"), false);
    if (!frameCarregado) {
      $("money-frame").src = MONEY_URL;
      frameCarregado = true;
    }
  }

  // ---- casa: cômodos e multi-casa ------------------------------------------------

  // Planta descrita pelo Gabriel. "real" = luz do quarto ligada à placa ESP32.
  function comodosPadrao() {
    return [
      { nome: "Sala", icone: "sofa", disp: [{ n: "Luz" }, { n: "TV" }] },
      { nome: "Cozinha", icone: "cozinha", disp: [{ n: "Luz" }, { n: "Lava-louça" }] },
      { nome: "Área de serviço", icone: "lavanderia", disp: [{ n: "Luz" }, { n: "Lavadora" }] },
      { nome: "Suíte", icone: "cama", disp: [{ n: "Luz", real: true }, { n: "Ar-condicionado" }] },
      { nome: "Quarto 2", icone: "cama", disp: [{ n: "Luz" }] },
      { nome: "Quarto 3", icone: "cama", disp: [{ n: "Luz" }] },
      { nome: "Banheiro", icone: "banho", disp: [{ n: "Luz" }] },
      { nome: "Banheiro 2", icone: "banho", disp: [{ n: "Luz" }] }
    ];
  }

  var ICO_COMODO = {
    sofa: "M4 11V8a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v3a2 2 0 0 0-2 2v2H6v-2a2 2 0 0 0-2-2zm-1 2h18v5h-2v-2H5v2H3z",
    cozinha: "M8 2v6a2 2 0 0 0 2 2v12h2V10a2 2 0 0 0 2-2V2h-1v5h-1V2h-1v5h-1V2zm9 0c-1.7 0-3 2-3 5s1 4 2 4v11h2V2z",
    lavanderia: "M6 2h12v20H6zm2 2v2h8V4zm4 4a5 5 0 1 0 0 10 5 5 0 0 0 0-10zm0 2a3 3 0 1 1 0 6 3 3 0 0 1 0-6z",
    cama: "M3 7v10h2v-3h14v3h2v-6a4 4 0 0 0-4-4H3zm2 2h5v3H5zm7 0h3a2 2 0 0 1 2 2v1h-5z",
    banho: "M7 2a2 2 0 0 0-2 2v7H3v2a5 5 0 0 0 3 4.6V20h2v-2h8v2h2v-2.4A5 5 0 0 0 21 13v-2H7V4h1v2h2V4a2 2 0 0 0-2-2z"
  };

  var casas, casaAtual = 0;

  function lerCasas() {
    try {
      var bruto = localStorage.getItem("jarvis.casas");
      if (bruto) return JSON.parse(bruto);
    } catch (e) {}
    return [{ nome: "Minha casa", comodos: comodosPadrao() }];
  }
  function salvarCasas() {
    try { localStorage.setItem("jarvis.casas", JSON.stringify(casas)); } catch (e) {}
  }

  function renderCasas() {
    var barra = $("casas");
    barra.textContent = "";
    for (var i = 0; i < casas.length; i++) {
      (function (i) {
        var b = document.createElement("button");
        b.type = "button";
        b.className = "casa-aba" + (i === casaAtual ? " ativa" : "");
        b.textContent = casas[i].nome;
        b.addEventListener("click", function () { casaAtual = i; renderCasas(); renderComodos(); });
        barra.appendChild(b);
      })(i);
    }
  }

  var editando = false;

  function iconeDoNome(nome) {
    var n = String(nome || "").toLowerCase();
    if (n.indexOf("banh") >= 0 || n.indexOf("lavabo") >= 0) return "banho";
    if (n.indexOf("cozinha") >= 0) return "cozinha";
    if (n.indexOf("servi") >= 0 || n.indexOf("lavand") >= 0) return "lavanderia";
    if (n.indexOf("sala") >= 0) return "sofa";
    return "cama";
  }

  function temReal(c) {
    for (var k = 0; k < c.disp.length; k++) if (c.disp[k].real) return true;
    return false;
  }

  function el(tag, cls, texto) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (texto != null) e.textContent = texto;
    return e;
  }

  // botão de apagar com duas batidas (sem confirm(): o WebView antigo trava com diálogos)
  function botaoApagar(rotulo, ao) {
    var b = el("button", "x", rotulo);
    b.type = "button";
    var t = null;
    b.addEventListener("click", function () {
      if (b.getAttribute("data-certeza") === "1") { clearTimeout(t); ao(); return; }
      b.setAttribute("data-certeza", "1");
      b.textContent = "apagar?";
      t = setTimeout(function () { b.removeAttribute("data-certeza"); b.textContent = rotulo; }, 3000);
    });
    return b;
  }

  function renderComodos() {
    var alvo = $("comodos");
    // tira a luz real de dentro dos cômodos antes de limpar, senão ela some do documento
    var real0 = $("luz-real");
    if (real0) { real0.setAttribute("hidden", ""); $("t-luz").appendChild(real0); }
    alvo.textContent = "";
    var casa = casas[casaAtual] || { nome: "", comodos: [] };
    var lista = casa.comodos || [];

    esconder($("editar-casa"), !editando);
    esconder($("add-comodo"), !editando);
    $("edit-casa").className = "add-casa" + (editando ? " ligado" : "");
    $("edit-casa").textContent = editando ? "pronto" : "editar";

    if (editando) {
      var nomeCasa = $("nome-casa");
      nomeCasa.value = casa.nome;
      $("apagar-casa").textContent = "";
      if (casas.length > 1) {
        $("apagar-casa").appendChild(botaoApagar("apagar casa", function () {
          casas.splice(casaAtual, 1);
          casaAtual = 0;
          salvarCasas(); renderCasas(); renderComodos();
        }));
      }
    }

    for (var i = 0; i < lista.length; i++) {
      (function (i) {
        var c = lista[i];
        var card = el("div", "comodo cartao");
        var cab = el("p", "comodo-tit");
        cab.innerHTML = '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path d="' +
          (ICO_COMODO[c.icone] || ICO_COMODO.cama) + '" fill="currentColor"/></svg>';
        if (editando) {
          var campo = el("input", "campo f1");
          campo.type = "text";
          campo.maxLength = 24;
          campo.value = c.nome;
          campo.setAttribute("aria-label", "Nome do cômodo");
          campo.addEventListener("change", function () {
            c.nome = campo.value.replace(/^\s+|\s+$/g, "") || c.nome;
            c.icone = iconeDoNome(c.nome);
            salvarCasas(); renderComodos();
          });
          cab.appendChild(campo);
          if (!temReal(c)) {
            cab.appendChild(botaoApagar("×", function () {
              lista.splice(i, 1); salvarCasas(); renderComodos();
            }));
          }
        } else {
          cab.appendChild(el("span", null, c.nome));
        }
        card.appendChild(cab);

        for (var k = 0; k < c.disp.length; k++) {
          (function (k) {
            var d = c.disp[k];
            if (d.real) {
              var real = $("luz-real");
              real.removeAttribute("hidden");
              card.appendChild(el("span", "disp-rot", d.n));
              card.appendChild(real);
            } else {
              var linha = el("div", "disp fx centro-v");
              linha.appendChild(el("span", "disp-nome f1", d.n));
              if (editando) {
                linha.appendChild(botaoApagar("×", function () {
                  c.disp.splice(k, 1); salvarCasas(); renderComodos();
                }));
              } else {
                linha.appendChild(el("span", "disp-tag", "não conectado"));
              }
              card.appendChild(linha);
            }
          })(k);
        }

        if (editando) {
          var novo = el("div", "disp fx centro-v");
          var entrada = el("input", "campo f1");
          entrada.type = "text";
          entrada.maxLength = 24;
          entrada.placeholder = "novo item (ex.: Ventilador)";
          var mais = el("button", "x mais", "+");
          mais.type = "button";
          mais.addEventListener("click", function () {
            var n = entrada.value.replace(/^\s+|\s+$/g, "");
            if (!n) return;
            c.disp.push({ n: n });
            salvarCasas(); renderComodos();
          });
          novo.appendChild(entrada);
          novo.appendChild(mais);
          card.appendChild(novo);
        }
        alvo.appendChild(card);
      })(i);
    }
  }

  function semLuzReal(lista) {
    for (var i = 0; i < lista.length; i++) {
      for (var k = 0; k < lista[i].disp.length; k++) delete lista[i].disp[k].real;
    }
    return lista;
  }

  function iniciarCasa() {
    casas = lerCasas();
    renderCasas();
    renderComodos();
    $("add-casa").addEventListener("click", function () {
      var nome = "Casa " + (casas.length + 1);
      // a luz real (placa ESP32) pertence só à primeira casa
      casas.push({ nome: nome, comodos: semLuzReal(comodosPadrao()) });
      casaAtual = casas.length - 1;
      editando = true;
      salvarCasas();
      renderCasas();
      renderComodos();
    });
    $("edit-casa").addEventListener("click", function () {
      editando = !editando;
      renderComodos();
    });
    $("nome-casa").addEventListener("change", function () {
      var n = $("nome-casa").value.replace(/^\s+|\s+$/g, "");
      if (n) { casas[casaAtual].nome = n; salvarCasas(); renderCasas(); }
    });
    $("add-comodo").addEventListener("click", function () {
      casas[casaAtual].comodos.push({ nome: "Novo cômodo", icone: "cama", disp: [{ n: "Luz" }] });
      salvarCasas();
      renderComodos();
    });
  }


  // ---- skills baixadas do GitHub (ficam em quarentena, nada é executado) --------

  function carregarSkills() {
    pedir("GET", "/api/skills/baixadas", null, function (e, lista) {
      var ul = $("skills-baixadas");
      ul.textContent = "";
      if (e || !lista || !lista.length) return;
      for (var i = 0; i < lista.length; i++) {
        (function (s) {
          var li = document.createElement("li");
          var nome = document.createElement("b");
          nome.textContent = s.link.replace("https://github.com/", "");
          var estado = document.createElement("span");
          estado.textContent = s.formato_jarvis ? "quarentena · formato JARVIS ok" : "quarentena · sem skill.json/skill.py";
          var x = document.createElement("button");
          x.type = "button";
          x.className = "x";
          x.textContent = "×";
          x.setAttribute("aria-label", "Apagar " + s.nome);
          x.addEventListener("click", function () {
            pedir("DELETE", "/api/skills/baixadas/" + encodeURIComponent(s.nome), null, function (er) {
              if (er) aviso("Não deu certo: " + er.message, "erro");
              carregarSkills();
            });
          });
          li.appendChild(nome); li.appendChild(estado); li.appendChild(x);
          ul.appendChild(li);
        })(lista[i]);
      }
    });
  }

  $("form-skill").addEventListener("submit", function (ev) {
    ev.preventDefault();
    var botao = $("btn-skill");
    var link = $("link-skill").value.replace(/^\s+|\s+$/g, "");
    if (!link) return;
    botao.setAttribute("aria-busy", "true");
    pedir("POST", "/api/skills/baixar", { link: link }, function (e) {
      botao.removeAttribute("aria-busy");
      if (e) { aviso("Não deu certo: " + e.message, "erro"); return; }
      $("link-skill").value = "";
      aviso("Skill baixada (em quarentena)", "ok");
      carregarSkills();
    });
  });

  // ---- espelhos: Clima e Segurança reaproveitam os dados já carregados ---------

  function espelhar() {
    function copia(de, para) { if ($(de) && $(para)) $(para).textContent = $(de).textContent; }
    copia("v-mov", "s-mov");
    copia("v-led-casa", "s-placa");
    copia("c-alexa", "s-alexa");
    copia("v-contato", "s-contato");
    copia("v-temp", "g-dentro-t");
    copia("v-umid", "g-dentro-u");
    var t = $("v-temp").textContent;
    $("g-dentro-t").textContent = t === "--" ? "--" : t + "°";
    $("g-dentro-u").textContent = $("v-umid").textContent === "--" ? "--" : $("v-umid").textContent + "%";
    var d = parseFloat(t);
    $("g-dif").textContent = (isNaN(d) || climaFora === null) ? "--" : ((d - climaFora >= 0 ? "+" : "") + (d - climaFora).toFixed(1) + "°");
    $("s-alertas").innerHTML = $("alertas").innerHTML;
    $("s-n").textContent = $("n-alertas").textContent;
  }

  // ---- mídia (Google Drive, tocada pelo PC) ----------------------------------

  var midia = { cat: "filmes", pilha: [], estado: null };
  var NOMES_CAT = { filmes: "Filmes", series: "Séries", musica: "Música", fotos: "Fotos", videos: "Vídeos", tv: "TV ao vivo", tvs: "TVs", config: "Nuvem" };

  function midiaAbas() {
    todos("#midia-abas button").forEach(function (b) {
      b.className = "casa-aba" + (b.getAttribute("data-cat") === midia.cat ? " ativa" : "");
    });
  }

  function midiaMsg(texto) {
    var el = $("midia-vazio");
    el.textContent = texto || "";
    esconder(el, !texto);
  }

  function midiaAbrir() {
    pedir("GET", "/api/midia/estado", null, function (e, j) {
      midia.estado = e ? { configurado: false } : j;
      midiaAba(midia.estado.configurado || midia.cat === "tvs" ? midia.cat : "config");
    });
  }

  function midiaAba(cat) {
    midia.cat = cat;
    midia.pilha = [];
    midiaAbas();
    $("midia-itens").innerHTML = "";
    midiaMsg("");
    esconder($("midia-config"), cat !== "config");
    esconder($("midia-lista"), cat === "config");
    esconder($("midia-voltar"), true);
    $("midia-caminho").textContent = NOMES_CAT[cat];
    if (cat === "config") {
      var est = midia.estado || {};
      $("drive-status").textContent = est.direto ? "Conectado ao seu Drive (pasta JARVIS)."
        : (est.configurado ? "Conectado pelo modo simples." : "Não conectado ainda.");
      esconder($("drive-form"), !!est.direto);
      esconder($("drive-desconectar"), !est.direto);
    } else if (cat === "tvs") {
      midiaMsg("Controle de TVs (ligar, desligar, volume) depende da integração com a Alexa ou da rede da TV. Ainda não está ligado; quando estiver, os aparelhos aparecem aqui.");
    } else if (!midia.estado || !midia.estado.configurado) {
      midiaMsg("Google Drive ainda não conectado. Toque em Nuvem para configurar.");
    } else if (cat === "tv") {
      midiaTv();
    } else {
      midiaListar("");
    }
  }

  function midiaItem(rotulo, nome, toca, onclick) {
    var li = document.createElement("li");
    li.setAttribute("data-toca", toca ? "true" : "false");
    var b = document.createElement("b");
    b.textContent = nome;
    var sp = document.createElement("span");
    sp.textContent = rotulo;
    li.appendChild(b);
    li.appendChild(sp);
    li.addEventListener("click", onclick);
    $("midia-itens").appendChild(li);
  }

  function midiaListar(pasta) {
    var url = "/api/midia/lista?cat=" + midia.cat + (pasta ? "&pasta=" + encodeURIComponent(pasta) : "");
    midiaMsg("carregando…");
    $("midia-itens").innerHTML = "";
    pedir("GET", url, null, function (e, j) {
      if (e) { midiaMsg(e.message); return; }
      var itens = j.itens || [];
      if (!j.direto && j.raiz) {
        // modo simples: uma pasta só, separa pela categoria escolhida
        itens = itens.filter(function (i) {
          if (i.pasta) return i.categoria === midia.cat || (midia.cat === "filmes" && i.categoria === "outros");
          return midia.cat === "musica" ? i.tipo === "audio" : (midia.cat === "fotos" ? i.tipo === "imagem" : i.tipo === "video");
        });
      } else {
        var quer = midia.cat === "musica" ? "audio" : (midia.cat === "fotos" ? "imagem" : "video");
        itens = itens.filter(function (i) { return i.pasta || i.tipo === quer; });
      }
      midiaMsg(itens.length ? "" : "Nada por aqui ainda. Coloque arquivos na pasta do Drive.");
      esconder($("midia-voltar"), !midia.pilha.length);
      itens.forEach(function (i) {
        if (i.pasta) {
          midiaItem("PASTA", i.nome, true, function () { midia.pilha.push(pasta); midiaListar(i.id); });
        } else {
          midiaItem(i.tipo === "imagem" ? "VER" : (i.toca ? "TOCAR" : "PRECISA CONVERTER"), i.nome.replace(/\.[A-Za-z0-9]{2,4}$/, ""), i.toca, function () {
            if (!i.toca && i.tipo !== "imagem") { aviso("Este formato não toca no tablet ainda (conversão no PC é a fase 2).", "erro"); return; }
            midiaTocar(i.nome, "/api/midia/stream/" + i.id, i.tipo);
          });
        }
      });
    });
  }

  function midiaTv() {
    midiaMsg("carregando canais…");
    pedir("GET", "/api/midia/tv", null, function (e, j) {
      if (e) { midiaMsg(e.message); return; }
      var cs = j.canais || [];
      midiaMsg(cs.length ? "" : "A lista de TV está vazia.");
      cs.forEach(function (c) {
        midiaItem("AO VIVO", c.nome, true, function () { midiaTocar(c.nome, c.url, "video"); });
      });
    });
  }

  function midiaTocar(nome, url, tipo) {
    var area = $("player-area");
    area.innerHTML = "";
    var m = document.createElement(tipo === "audio" ? "audio" : (tipo === "imagem" ? "img" : "video"));
    if (tipo !== "imagem") { m.controls = true; m.autoplay = true; m.setAttribute("preload", "auto"); }
    m.src = url;
    m.addEventListener("error", function () { aviso("Não consegui abrir. Pode ser formato ou o Drive recusou o arquivo.", "erro"); });
    area.appendChild(m);
    $("player-nome").textContent = nome;
    esconder($("midia-player"), false);
  }

  function midiaFecharPlayer() {
    var area = $("player-area");
    var m = area.firstChild;
    if (m) { try { m.pause(); m.removeAttribute("src"); m.load(); } catch (e) {} }
    area.innerHTML = "";
    esconder($("midia-player"), true);
  }

  todos("#midia-abas button").forEach(function (b) {
    b.addEventListener("click", function () { midiaAba(b.getAttribute("data-cat")); });
  });
  $("midia-voltar").addEventListener("click", function () {
    var anterior = midia.pilha.pop();
    midiaListar(anterior || "");
    if (!midia.pilha.length) esconder($("midia-voltar"), true);
  });
  var driveTimer = null;
  function driveVerificar() {
    pedir("POST", "/api/midia/oauth/verificar", {}, function (e, j) {
      if (e) { esconder($("drive-codigo"), true); aviso(e.message, "erro"); return; }
      if (!j.pronto) { driveTimer = setTimeout(driveVerificar, 5000); return; }
      esconder($("drive-codigo"), true);
      aviso("Drive conectado. Pastas criadas.", "ok");
      midiaAbrir();
    });
  }
  $("drive-conectar").addEventListener("click", function () {
    var corpo = { client_id: $("drive-cid").value.replace(/^\s+|\s+$/g, ""), client_secret: $("drive-csec").value.replace(/^\s+|\s+$/g, "") };
    pedir("POST", "/api/midia/oauth/iniciar", corpo, function (e, j) {
      if (e) { aviso(e.message, "erro"); return; }
      $("drive-csec").value = "";
      $("drive-url").textContent = j.url;
      $("drive-cod").textContent = j.codigo;
      esconder($("drive-codigo"), false);
      clearTimeout(driveTimer);
      driveTimer = setTimeout(driveVerificar, (j.intervalo || 5) * 1000);
    });
  });
  $("drive-desconectar").addEventListener("click", function () {
    acao(this, "POST", "/api/midia/oauth/desconectar", {}, "Desconectado");
    setTimeout(midiaAbrir, 600);
  });
  $("player-fechar").addEventListener("click", midiaFecharPlayer);
  $("drive-salvar").addEventListener("click", function () {
    var corpo = {};
    var pasta = $("drive-pasta").value.replace(/^\s+|\s+$/g, "");
    var chave = $("drive-chave").value.replace(/^\s+|\s+$/g, "");
    var tv = $("drive-tv").value.replace(/^\s+|\s+$/g, "");
    if (pasta) corpo.pasta = pasta;
    if (chave) corpo.chave = chave;
    if (tv) corpo.tv = tv;
    acao(this, "POST", "/api/midia/config", corpo, "Nuvem salva");
    $("drive-chave").value = "";
    setTimeout(midiaAbrir, 800);
  });

  // ---- mais ------------------------------------------------------------------

  $("mais-recarregar").addEventListener("click", function () { location.reload(); });
  $("mais-tela").addEventListener("click", function () {
    var d = document.documentElement;
    var f = d.requestFullscreen || d.webkitRequestFullscreen || d.webkitRequestFullScreen;
    if (f) { try { f.call(d); } catch (e) {} } else aviso("Este navegador não tem tela cheia.", "erro");
  });

  // ---- início -----------------------------------------------------------------

  iniciarCasa();
  aplicarMotivos();
  conectar();
  carregarClima();
  carregarSkills();
  setInterval(carregarClima, 15 * 60 * 1000);
})();
