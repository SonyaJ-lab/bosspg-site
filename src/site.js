/* Lead forms: send to the Google Apps Script endpoint (Sheet + email + Slack). */
(function () {
  var ENDPOINT = window.BOSS_FORM_ENDPOINT || "";
  var CONSENT_VERSION = "sms-optin-2026-09-08";

  function setStatus(form, text, kind) {
    var s = form.querySelector(".form-status");
    if (!s) return;
    s.textContent = text;
    s.className = "form-status" + (kind ? " " + kind : "");
  }

  document.querySelectorAll("form.lead-form").forEach(function (form) {
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      if (!form.checkValidity()) {
        form.reportValidity();
        return;
      }
      if (form.website && form.website.value) return; // bot filled the hidden field
      if (!ENDPOINT) {
        setStatus(form, "Sorry, the form isn't connected yet. Please call or text (470) 570-3320.", "err");
        return;
      }
      var data = new URLSearchParams(new FormData(form));
      data.delete("website");
      if (!data.get("sms_consent")) data.set("sms_consent", "no");
      data.set("consent_version", CONSENT_VERSION);
      data.set("page", location.pathname);
      data.set("referrer", document.referrer || "");
      var btn = form.querySelector("button[type=submit]");
      if (btn) btn.disabled = true;
      setStatus(form, "Sending...", "");
      fetch(ENDPOINT, { method: "POST", mode: "no-cors", body: data })
        .then(function () {
          form.reset();
          setStatus(form, "Thank you! We got your information and will reach out shortly. Need us sooner? Call or text (470) 570-3320.", "ok");
          if (window.gtag) window.gtag("event", "generate_lead", { form_name: data.get("form") });
        })
        .catch(function () {
          setStatus(form, "Something went wrong sending your form. Please call or text (470) 570-3320.", "err");
        })
        .finally(function () { if (btn) btn.disabled = false; });
    });
  });
})();
