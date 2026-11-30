/* ACDC Electronics — comportamiento de la interfaz (sin dependencias externas) */
(function () {
  "use strict";
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };

  // ---- avisos flotantes (los mensajes flash del servidor llegan como data-toast)
  function toast(texto, tipo) {
    var cont = $(".toasts");
    if (!cont) { cont = document.createElement("div"); cont.className = "toasts"; cont.setAttribute("role", "status"); document.body.appendChild(cont); }
    var t = document.createElement("div");
    t.className = "toast " + (tipo || "");
    t.innerHTML = "<div></div><button aria-label='Cerrar aviso'>×</button>";
    t.firstChild.textContent = texto;
    t.lastChild.onclick = function () { t.remove(); };
    cont.appendChild(t);
    setTimeout(function () { t.remove(); }, tipo === "error" ? 9000 : 5000);
  }
  window.acdcToast = toast;
  $$("[data-toast]").forEach(function (el) { toast(el.dataset.toast, el.dataset.tipo); el.remove(); });

  // ---- confirmación antes de acciones importantes
  var dlg = $("#confirmar");
  $$("form[data-confirmar]").forEach(function (f) {
    f.addEventListener("submit", function (e) {
      if (f.dataset.confirmado === "1" || !dlg) return;
      e.preventDefault();
      $("#confirmar-texto").textContent = f.dataset.confirmar;
      $("#confirmar-si").textContent = f.dataset.boton || "Sí, continuar";
      dlg.showModal();
      $("#confirmar-si").onclick = function () { dlg.close(); f.dataset.confirmado = "1"; f.requestSubmit ? f.requestSubmit(e.submitter) : f.submit(); };
    });
  });
  if (dlg) $("#confirmar-no").onclick = function () { dlg.close(); };

  // ---- diálogos de formularios
  $$("[data-abrir]").forEach(function (b) { b.addEventListener("click", function () { var d = document.getElementById(b.dataset.abrir); if (d) d.showModal(); }); });
  $$("dialog [data-cerrar]").forEach(function (b) { b.addEventListener("click", function () { b.closest("dialog").close(); }); });
  $$("dialog[data-abierto='1']").forEach(function (d) { d.showModal(); });

  // ---- panel de ayuda contextual
  var ayuda = $(".ayuda-panel");
  $$("[data-ayuda]").forEach(function (b) { b.addEventListener("click", function () { ayuda && ayuda.classList.toggle("abierto"); }); });
  if (ayuda) $(".cerrar", ayuda).onclick = function () { ayuda.classList.remove("abierto"); };

  // ---- consejos que se pueden ocultar (se recuerda por navegador)
  $$(".nota[data-id]").forEach(function (n) {
    var clave = "acdc-nota-" + n.dataset.id;
    try { if (localStorage.getItem(clave)) { n.remove(); return; } } catch (e) { /* sin almacenamiento */ }
    var b = $(".cerrar", n);
    if (b) b.onclick = function () { n.remove(); try { localStorage.setItem(clave, "1"); } catch (e) { /* nada */ } };
  });

  // ---- menú lateral en celular
  var lateral = $(".lateral");
  $$(".boton-menu").forEach(function (b) { b.onclick = function () { lateral.classList.toggle("abierto"); }; });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape") { lateral && lateral.classList.remove("abierto"); ayuda && ayuda.classList.remove("abierto"); } });

  // ---- filas de tabla clicables
  $$("tr[data-href]").forEach(function (tr) { tr.classList.add("clic"); tr.addEventListener("click", function (e) { if (!e.target.closest("a,button,form,input,select")) location.href = tr.dataset.href; }); });

  // ---- validación amable en el navegador (el servidor vuelve a validar todo)
  $$("form[data-validar]").forEach(function (f) {
    f.setAttribute("novalidate", "");
    f.addEventListener("submit", function (e) {
      var primero = null;
      $$("input,select,textarea", f).forEach(function (c) {
        var cont = c.closest(".campo"); if (!cont) return;
        var msg = $(".msg-error", cont);
        if (!c.checkValidity()) {
          if (!msg) { msg = document.createElement("span"); msg.className = "msg-error"; cont.appendChild(msg); }
          msg.textContent = c.dataset.msg || c.validationMessage;
          cont.classList.add("error");
          primero = primero || c;
        } else if (msg && !msg.dataset.servidor) { msg.remove(); cont.classList.remove("error"); }
      });
      if (primero) { e.preventDefault(); primero.focus(); toast("Revisa los campos marcados en rojo.", "error"); }
    });
  });

  // ---- contador de caracteres
  $$("textarea[maxlength]").forEach(function (t) {
    var s = document.createElement("small"); t.after(s);
    var f = function () { s.textContent = t.value.length + " / " + t.maxLength + " caracteres"; }; t.addEventListener("input", f); f();
  });

  // ---- cotización: total en vivo
  var cot = $("#form-cotizar");
  if (cot) {
    var calc = function () {
      var mo = parseFloat(($("[name=mano_obra]", cot).value || "0").replace(",", ".")) || 0, rep = 0;
      $$("[data-precio]", cot).forEach(function (i) { rep += (parseInt(i.value, 10) || 0) * parseFloat(i.dataset.precio); });
      $("#total-rep").textContent = "S/ " + rep.toFixed(2);
      $("#total-cot").textContent = "S/ " + (mo + rep).toFixed(2);
    };
    cot.addEventListener("input", calc); calc();
  }

  // ---- pago: el número de operación solo aplica a pagos digitales
  $$("select[name=metodo]").forEach(function (s) {
    var op = s.form && s.form.querySelector("[data-operacion]");
    var f = function () { if (op) op.style.display = s.value === "Efectivo" ? "none" : ""; };
    s.addEventListener("change", f); f();
  });

  // ---- estrellas de calificación
  $$(".estrellas").forEach(function (g) {
    var inp = $("input[type=hidden]", g);
    $$("button", g).forEach(function (b, i, todos) {
      b.onclick = function () { inp.value = i + 1; todos.forEach(function (x, j) { x.textContent = j <= i ? "★" : "☆"; x.setAttribute("aria-pressed", j <= i); }); };
    });
  });

  // ---- asistente de diagnóstico
  var asis = $(".asistente"), abrir = $(".asistente-btn");
  if (asis && abrir) {
    var caja = $(".mensajes", asis), opc = $(".opciones", asis), frm = $("form", asis);
    var burbuja = function (t, quien) { var b = document.createElement("div"); b.className = "burbuja " + quien; b.textContent = t; caja.appendChild(b); caja.scrollTop = caja.scrollHeight; };
    var enviar = function (texto) {
      burbuja(texto, "yo");
      fetch(asis.dataset.url, { method: "POST", headers: { "Content-Type": "application/json", "X-CSRF": asis.dataset.csrf }, body: JSON.stringify({ mensaje: texto }) })
        .then(function (r) { return r.json(); })
        .then(function (r) {
          burbuja(r.respuesta, "bot"); opc.innerHTML = "";
          (r.opciones || []).forEach(function (o) { var b = document.createElement("button"); b.className = "btn sec chico"; b.type = "button"; b.textContent = o; b.onclick = function () { enviar(o); }; opc.appendChild(b); });
          if (r.accion === "abrir_formulario" || (r.accion === "sugerir_registro" && texto === "Registrar solicitud")) location.href = asis.dataset.solicitar;
          if (r.accion === "consultar_estado") location.href = asis.dataset.seguimiento;
          var diag = document.querySelector("[name=diagnostico_chatbot]"); if (diag && r.accion === "sugerir_registro") diag.value = r.respuesta.slice(0, 200);
        })
        .catch(function () { burbuja("No pude conectarme. Escríbenos por WhatsApp.", "bot"); });
    };
    abrir.onclick = function () { asis.classList.toggle("abierto"); if (!caja.children.length) enviar("Hola"); };
    $("header button", asis).onclick = function () { asis.classList.remove("abierto"); };
    frm.onsubmit = function (e) { e.preventDefault(); var i = $("input", frm); if (i.value.trim()) { enviar(i.value.trim()); i.value = ""; } };
  }
})();
