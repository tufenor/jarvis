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
  var ultimaAtividade = "";

  // ---- relógio e telas ------------------------------------------------------

  function relogio() {
    $("hora").textContent = new Date().toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" });
  }
  relogio();
  setInterval(relogio, 1000);

  function irPara(nome) {
    ["inicio", "luz", "voz", "money", "sistema"].forEach(function (t) {
      $("t-" + t).hidden = t !== nome;
    });
    todos(".menu button").forEach(function (b) {
      var ativo = b.dataset.tela === nome;
      b.classList.toggle("ativo", ativo);
      b.setAttribute("aria-current", ativo ? "page" : "false");
    });
    if (nome === "money") abrirMoney();
  }
  todos(".menu button").forEach(function (b) {
    b.addEventListener("click", function () { irPara(b.dataset.tela); });
  });

  // ---- avisos e chamadas ao servidor ----------------------------------------

  function aviso(texto, tipo) {
    var el = $("aviso");
    el.textContent = texto;
    el.dataset.tipo = tipo || "";
    el.hidden = false;
    clearTimeout(avisoTimer);
    avisoTimer = setTimeout(function () { el.hidden = true; }, 4000);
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
    chip("chip-servidor", false, "RECONECTANDO");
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
    function d2(n) { return (n < 10 ? "0" : "") + n; }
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
    $("detalhe").textContent = a.detalhe || "";
    $("rotulo-fala").textContent = a.falante || "VOCÊ";
    $("ultima-fala").textContent = a.ultima_fala || "—";
    $("ultima-resposta").textContent = a.ultima_resposta || "—";
    $("versao").textContent = rec.voz ? " · VOZ ATIVA" : " · MODO TEXTO";

    chip("chip-servidor", conectado, conectado ? "AO VIVO" : "RECONECTANDO");
    chip("chip-placa", !!p.online, p.online ? "PLACA OK" : "PLACA OFF");
    chip("chip-voz", ouvindoOk, ouvindoOk ? "VOZ OK" : "VOZ OFF");

    $("v-temp").textContent = p.online ? numero(p.temperatura, 0) : "--";
    $("v-umid").textContent = p.online ? numero(p.umidade, 0) : "--";
    $("v-mov").textContent = !p.online ? "--" : (p.movimento ? "SIM" : "NÃO");
    $("v-led").textContent = !p.online ? "--" : (p.led ? "ACESA" : "APAGADA");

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
    if (!alexa.configurada) dispositivo("alexa", false, "NÃO CONFIGURADA");
    else if (alexa.conectada) dispositivo("alexa", true, "CONECTADA");
    else dispositivo("alexa", "parcial", "SEM CONEXÃO");
    dispositivo("money", MONEY_URL ? "parcial" : false, MONEY_URL ? "CONFIGURADO" : "NÃO CONECTADO");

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
    el.hidden = !motivo;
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
    var texto = entrada.value.trim();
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
      $("money-sem").hidden = false;
      $("money-frame").hidden = true;
      $("money-motivo").textContent = "O endereço da versão web do Money AI ainda não foi configurado.";
      return;
    }
    $("money-sem").hidden = true;
    $("money-frame").hidden = false;
    if (!frameCarregado) {
      $("money-frame").src = MONEY_URL;
      frameCarregado = true;
    }
  }

  // ---- início -----------------------------------------------------------------

  aplicarMotivos();
  conectar();
})();
