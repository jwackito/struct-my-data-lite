(function () {
  function tr(key, args) {
    return window.t ? window.t(key, args) : key;
  }

  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text != null) node.textContent = text;
    return node;
  }

  function toastContainer() {
    var host = document.getElementById("smd-toast-container");
    if (host) return host;
    host = document.createElement("div");
    host.id = "smd-toast-container";
    document.body.appendChild(host);
    return host;
  }

  function positionToastContainer(host) {
    var anchor =
      document.querySelector(".studio-topbar") ||
      document.querySelector(".nav");
    if (!anchor) return;
    var bottom = anchor.getBoundingClientRect().bottom;
    if (bottom > 0) host.style.top = Math.round(bottom + 12) + "px";
  }

  function repositionToasts() {
    var host = document.getElementById("smd-toast-container");
    if (host && host.children.length) positionToastContainer(host);
  }

  document.addEventListener("i18n:changed", repositionToasts);
  window.addEventListener("load", repositionToasts);

  function toast(message, opts) {
    if (!message) return;
    opts = opts || {};
    var host = toastContainer();
    positionToastContainer(host);
    var node = el("div", "toast" + (opts.error ? " error" : ""));
    var icon = el("span", "toast-icon", opts.error ? "!" : "\u2713");
    var body = el("span", "toast-body", message);
    node.appendChild(icon);
    node.appendChild(body);
    node.setAttribute("role", "status");
    node.setAttribute("aria-live", "polite");
    host.appendChild(node);
    setTimeout(function () {
      node.classList.add("toast-hide");
      setTimeout(function () { node.remove(); }, 220);
    }, opts.duration || 3000);
  }

  function openDialog(opts, withInput) {
    opts = opts || {};
    return new Promise(function (resolve) {
      var dialog = el("dialog", "smd-dialog");
      var form = el("form", "smd-dialog-form");
      form.method = "dialog";

      var header = el("div", "smd-dialog-header");
      var icon = el(
        "div",
        "smd-dialog-icon " + (opts.danger ? "danger" : withInput ? "info" : ""),
        opts.danger ? "!" : withInput ? "?" : "!"
      );
      var content = el("div", "smd-dialog-content");
      content.appendChild(el("h2", null, opts.title || tr("Confirm")));
      if (opts.message) content.appendChild(el("p", null, opts.message));
      header.appendChild(icon);
      header.appendChild(content);
      form.appendChild(header);

      var input = null;
      if (withInput) {
        var label = el("label", null, opts.label || "");
        input = el("input", null, null);
        input.type = "text";
        input.value = opts.value || "";
        if (opts.placeholder) input.placeholder = opts.placeholder;
        label.appendChild(input);
        form.appendChild(label);
      }

      var actions = el("div", "smd-dialog-actions");
      var cancel = el("button", null, opts.cancelLabel || tr("Cancel"));
      cancel.type = "submit";
      cancel.value = "cancel";
      var confirm = el("button", opts.danger ? "danger" : "primary", opts.confirmLabel || tr("Confirm"));
      confirm.type = "submit";
      confirm.value = "confirm";
      actions.appendChild(cancel);
      actions.appendChild(confirm);
      form.appendChild(actions);
      dialog.appendChild(form);

      if (input) {
        form.addEventListener("keydown", function (evt) {
          if (evt.key === "Enter") {
            evt.preventDefault();
            dialog.returnValue = "confirm";
            dialog.close();
          }
        });
      }

      dialog.addEventListener("close", function () {
        var confirmed = dialog.returnValue === "confirm";
        var value = input ? input.value.trim() : null;
        dialog.remove();
        if (!confirmed) {
          resolve(null);
        } else {
          resolve(input ? value : true);
        }
      });

      document.body.appendChild(dialog);
      if (dialog.showModal) dialog.showModal();
      else dialog.setAttribute("open", "open");
      setTimeout(function () {
        (input || confirm).focus();
      }, 0);
    });
  }

  function confirm(opts) {
    return openDialog(opts, false).then(function (result) {
      return result === true;
    });
  }

  function prompt(opts) {
    return openDialog(opts, true);
  }

  window.SMDUI = {
    toast: toast,
    confirm: confirm,
    prompt: prompt,
  };
})();
