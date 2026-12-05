/* JARVIS OS · tela de entrada do Tab 3 (Android 4.x: ES5, XHR, sem variáveis CSS).
   1) Apresentação com a marca, esperando o servidor responder (tenta sem parar).
   2) Se ainda não entrou: teclado numérico estilo iPhone, senha de 6 dígitos.
   Uso: <script src="entrada.js"></script> no fim do <body> do tab3/index.html. */
(function () {
  var CSS = ''
    + '#je{position:fixed;left:0;top:0;right:0;bottom:0;z-index:99999;background:#05080d;color:#e8f4ff;'
    + 'font-family:Arial,Helvetica,sans-serif;text-align:center;-webkit-user-select:none;user-select:none}'
    + '#je .c{position:absolute;left:0;right:0;top:50%;-webkit-transform:translateY(-50%);transform:translateY(-50%)}'
    + '#je .logo{font-size:54px;letter-spacing:14px;font-weight:bold;color:#37d6ff;text-shadow:0 0 24px rgba(55,214,255,.6)}'
    + '#je .sub{font-size:15px;letter-spacing:6px;color:#7fa6bd;margin-top:6px}'
    + '#je .msg{font-size:15px;color:#9cc3d8;margin-top:26px;min-height:20px}'
    + '#je .barra{width:240px;height:3px;background:#12202c;margin:18px auto 0;overflow:hidden;position:relative}'
    + '#je .barra i{position:absolute;top:0;left:0;width:80px;height:3px;background:#37d6ff;'
    + '-webkit-animation:jecorre 1.3s linear infinite;animation:jecorre 1.3s linear infinite}'
    + '@-webkit-keyframes jecorre{from{left:-80px}to{left:240px}}@keyframes jecorre{from{left:-80px}to{left:240px}}'
    + '#je .pontos{height:22px;margin:14px 0 10px}'
    + '#je .pontos b{display:inline-block;width:16px;height:16px;border:2px solid #37d6ff;border-radius:50%;margin:0 9px}'
    + '#je .pontos b.on{background:#37d6ff}'
    + '#je .tecl{width:300px;margin:0 auto;overflow:hidden}'
    + '#je .t{float:left;width:72px;height:72px;margin:6px 14px;border-radius:50%;background:#14222e;'
    + 'color:#fff;font-size:30px;line-height:72px;cursor:pointer}'
    + '#je .t:active{background:#37d6ff;color:#05080d}'
    + '#je .t.v{background:transparent;cursor:default}'
    + '#je .t.pq{font-size:15px;color:#9cc3d8;background:transparent}'
    + '#je .erro{color:#ff6b6b}'
    + '@-webkit-keyframes jetrem{0%,100%{margin-left:0}25%{margin-left:-14px}75%{margin-left:14px}}'
    + '#je .tremer{-webkit-animation:jetrem .35s;animation:jetrem .35s}';

  function pedir(metodo, url, corpo, cb) {
    var x = new XMLHttpRequest();
    x.open(metodo, url, true);
    x.timeout = 4000;
    if (corpo) { x.setRequestHeader('Content-Type', 'application/json'); }
    x.onreadystatechange = function () { if (x.readyState === 4) { cb(x.status); } };
    x.ontimeout = function () { cb(0); };
    try { x.send(corpo ? JSON.stringify(corpo) : null); } catch (e) { cb(0); }
  }

  var st = document.createElement('style');
  st.appendChild(document.createTextNode(CSS));
  document.getElementsByTagName('head')[0].appendChild(st);

  var raiz = document.createElement('div');
  raiz.id = 'je';
  document.body.appendChild(raiz);

  var tentativas = 0, digitos = '', ocupado = false;

  function abrir() {
    raiz.style.opacity = '0';
    raiz.style.webkitTransition = raiz.style.transition = 'opacity .4s';
    setTimeout(function () { if (raiz.parentNode) { raiz.parentNode.removeChild(raiz); } }, 450);
  }

  function apresentacao(texto) {
    raiz.innerHTML = '<div class="c"><div class="logo">J.A.R.V.I.S</div>'
      + '<div class="sub">O S</div><div class="barra"><i></i></div>'
      + '<div class="msg">' + texto + '</div></div>';
  }

  function esperarServidor() {
    tentativas++;
    apresentacao(tentativas < 3 ? 'Iniciando…' : 'Conectando ao JARVIS… (tentativa ' + tentativas + ')');
    pedir('GET', '/api/saude', null, function (s) {
      if (s === 200) { conferirSessao(); } else { setTimeout(esperarServidor, 2000); }
    });
  }

  function conferirSessao() {
    // Rota protegida: 200 = já entrou neste aparelho; 401 = pede a senha.
    pedir('GET', '/api/diagnostico', null, function (s) {
      if (s === 401) { teclado(''); } else { setTimeout(abrir, 700); }
    });
  }

  function teclado(aviso, ruim) {
    digitos = '';
    var p = '', n = ['1','2','3','4','5','6','7','8','9','','0','⌫'], i, h = '';
    for (i = 0; i < 6; i++) { p += '<b></b>'; }
    for (i = 0; i < n.length; i++) {
      h += '<div class="t' + (n[i] === '' ? ' v' : (n[i] === 'del' ? ' pq' : '')) + '" data-k="' + n[i] + '">' + (n[i] === 'del' ? 'Apagar' : n[i]) + '</div>';
    }
    raiz.innerHTML = '<div class="c"><div class="logo" style="font-size:34px;letter-spacing:10px">J.A.R.V.I.S</div>'
      + '<div class="msg' + (ruim ? ' erro' : '') + '" id="jemsg">' + (aviso || 'Digite a senha') + '</div>'
      + '<div class="pontos" id="jepts">' + p + '</div><div class="tecl" id="jetec">' + h + '</div></div>';
    var tec = document.getElementById('jetec');
    tec.onclick = function (e) {
      var k = (e.target || e.srcElement).getAttribute('data-k');
      if (k === null || k === '' || ocupado) { return; }
      if (k === 'del') { digitos = digitos.slice(0, -1); } else if (digitos.length < 6) { digitos += k; }
      pintar();
      if (digitos.length === 6) { enviar(); }
    };
  }

  function pintar() {
    var b = document.getElementById('jepts').getElementsByTagName('b'), i;
    for (i = 0; i < b.length; i++) { b[i].className = i < digitos.length ? 'on' : ''; }
  }

  function enviar() {
    ocupado = true;
    pedir('POST', '/login', { senha: digitos }, function (s) {
      ocupado = false;
      if (s === 200) { document.getElementById('jemsg').innerHTML = 'Bem-vindo'; setTimeout(abrir, 500); }
      else if (s === 401) {
        var pts = document.getElementById('jepts');
        pts.className = 'pontos tremer';
        setTimeout(function () { teclado('Senha errada, tente de novo', true); }, 400);
      } else if (s === 503) { teclado('Defina uma senha no JARVIS do PC', true); }
      else { teclado('Sem conexão com o JARVIS', true); }
    });
  }

  esperarServidor();
})();
