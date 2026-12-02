from __future__ import annotations
import os, sys, json, hashlib
from pathlib import Path
sys.path.insert(0, os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient

api = SiteFilesApiClient.from_environment()
art = Path(os.environ["CLOUD_TASK_ARTIFACTS"])
art.mkdir(parents=True, exist_ok=True)

EXPECTED = {
    "includes/head.php": "3620c8701a5e88835565cbd8d398879758e15d23a81509fdd0e6e934dcd5d716",
    "includes/after-footer.php": "bbeb23d3475a2cd1f0ef5a180df54833f0194c7a5523c6e200f18e3c44aedf75",
}
MARKERS = {
    "head": "site-unified-service-page-background",
    "footer": "site-global-phone-mask",
}
report = {
    "status": "started",
    "files": {},
    "database_accessed": False,
    "database_modified": False,
    "credentials_emitted": False,
    "site_files_modified": False,
    "phone_mask_scope": [
        "input[type=tel]",
        "input[name*=phone]",
        "input[name*=tel]",
        "input[id*=phone]",
        "input[id*=tel]",
        "input[autocomplete=tel]"
    ],
    "existing_callback_mask_preserved": True,
    "background_reference": "#fff9e8",
    "rollback_errors": []
}

originals = {}
updated = {}

# Read current site versions and refuse to overwrite if they changed since audit.
for path, expected_sha in EXPECTED.items():
    raw = api.read_bytes(path)
    actual_sha = hashlib.sha256(raw).hexdigest()
    if actual_sha != expected_sha:
        raise RuntimeError(f"Source changed after audit; refusing to overwrite {path} (sha256 mismatch).")
    originals[path] = raw
    report["files"][path] = {
        "before_sha256": actual_sha,
        "before_bytes": len(raw)
    }

head = originals["includes/head.php"].decode("utf-8-sig")
footer = originals["includes/after-footer.php"].decode("utf-8-sig")

if MARKERS["head"] in head or MARKERS["footer"] in footer:
    raise RuntimeError("The fix marker already exists; refusing to add a duplicate patch.")

background_css = r'''
<style id="site-unified-service-page-background">
/* Use the same warm ivory page surface as /kontakty/ (#fff9e8).
   White service cards and intentional dark CTA panels remain unchanged. */
main.sdr,
main.sdi,
main.sf-page,
main.sr-page,
main.ss-page {
  background-color: #fff9e8 !important;
  background-image: none !important;
}

/* Service directory and category sections */
main.sdr .sdr-services,
main.sdr .sdr-faq,
main.sdi .sdi-how,

/* Shared detail-page template used by foundation, roofing, exterior,
   interior, repair and additional-work service cards */
main.sf-page .sf-intro,
main.sf-page .sf-quick-nav-wrap,
main.sf-page .sf-advantages,
main.sf-page .sf-types,
main.sf-page .sf-process,
main.sf-page .sf-quality,
main.sf-page .sf-gallery-section,
main.sf-page .sf-estimate,
main.sf-page .sf-faq-section,
main.sf-page .sf-order-section,
main.sf-page .sf-editorial,
main.sf-page .sf-editorial-reverse,
main.sf-page .sf-order-section-v2,

/* Special roofing repair page */
main.sr-page .sr-intro,
main.sr-page .sr-quick-nav-wrap,
main.sr-page .sr-scope,
main.sr-page .sr-process,
main.sr-page .sr-quality,
main.sr-page .sr-estimate,
main.sr-page .sr-faq-section,

/* Special siding page */
main.ss-page .ss-intro,
main.ss-page .ss-quick-nav-wrap,
main.ss-page .ss-options,
main.ss-page .ss-details,
main.ss-page .ss-process,
main.ss-page .ss-price {
  background-color: #fff9e8 !important;
  background-image: none !important;
}
</style>
'''
if head.count("</head>") != 1:
    raise RuntimeError("Expected exactly one closing </head> in includes/head.php.")
head_new = head.replace("</head>", background_css + "\n</head>", 1)

phone_script = r'''
<script id="site-global-phone-mask">
(function () {
  'use strict';

  /* Shared Russian phone formatter for all site forms.
     The existing callback drawer input [data-phone-mask] keeps its
     established handler; every other phone input is covered here. */
  var phoneSelector = [
    'input[type="tel"]',
    'input[name*="phone" i]',
    'input[name*="tel" i]',
    'input[id*="phone" i]',
    'input[id*="tel" i]',
    'input[autocomplete="tel"]'
  ].join(',');

  function isPhoneInput(input) {
    return !!(
      input &&
      input.nodeType === 1 &&
      input.tagName === 'INPUT' &&
      input.matches &&
      input.matches(phoneSelector) &&
      !input.hasAttribute('data-phone-mask')
    );
  }

  function formatRussianPhone(value) {
    var digits = String(value || '').replace(/\D/g, '');
    if (!digits) return '';

    if (digits.charAt(0) === '8') {
      digits = '7' + digits.slice(1);
    } else if (digits.charAt(0) !== '7') {
      digits = '7' + digits;
    }

    digits = digits.slice(0, 11);
    var rest = digits.slice(1);
    var result = '+7';

    if (rest.length) result += ' (' + rest.slice(0, 3);
    if (rest.length >= 3) result += ')';
    if (rest.length > 3) result += ' ' + rest.slice(3, 6);
    if (rest.length > 6) result += '-' + rest.slice(6, 8);
    if (rest.length > 8) result += '-' + rest.slice(8, 10);

    return result;
  }

  function formatInput(input) {
    if (!isPhoneInput(input)) return;

    var current = input.value || '';
    if (!/\d/.test(current)) return;

    var caret = null;
    try {
      caret = input.selectionStart;
    } catch (ignore) {}

    var digits = current.replace(/\D/g, '');
    var digitsBeforeCaret = caret === null
      ? null
      : (current.slice(0, caret).match(/\d/g) || []).length;

    /* If the user starts with a national number (for example 9...), the
       formatter adds the Russian country digit. An initial 8 is replaced
       by 7 and therefore does not add an extra digit. */
    var addsCountryDigit = digits.charAt(0) !== '7' && digits.charAt(0) !== '8';
    var formatted = formatRussianPhone(current);
    if (!formatted || formatted === current) return;

    input.value = formatted;

    if (
      digitsBeforeCaret !== null &&
      document.activeElement === input &&
      typeof input.setSelectionRange === 'function'
    ) {
      var wantedDigits = Math.min(11, digitsBeforeCaret + (addsCountryDigit ? 1 : 0));
      var seenDigits = 0;
      var nextCaret = formatted.length;

      for (var i = 0; i < formatted.length; i++) {
        if (/\d/.test(formatted.charAt(i))) seenDigits++;
        if (seenDigits >= wantedDigits) {
          nextCaret = i + 1;
          break;
        }
      }

      try {
        input.setSelectionRange(nextCaret, nextCaret);
      } catch (ignore) {}
    }
  }

  function scan(root) {
    if (!root) return;

    if (root.nodeType === 1 && isPhoneInput(root)) {
      formatInput(root);
    }

    if (root.querySelectorAll) {
      var fields = root.querySelectorAll(phoneSelector);
      for (var i = 0; i < fields.length; i++) {
        formatInput(fields[i]);
      }
    }
  }

  /* Delegated events cover every current and future form, including forms
     rendered dynamically and the six shared service templates. */
  document.addEventListener('input', function (event) {
    formatInput(event.target);
  }, true);

  document.addEventListener('change', function (event) {
    formatInput(event.target);
  }, true);

  document.addEventListener('focusout', function (event) {
    formatInput(event.target);
  }, true);

  /* Apply the same format to prefilled/autofilled fields on initial load. */
  scan(document);

  /* Catch fields added after initial page render. */
  if (window.MutationObserver && document.documentElement) {
    var observer = new MutationObserver(function (records) {
      for (var i = 0; i < records.length; i++) {
        for (var j = 0; j < records[i].addedNodes.length; j++) {
          var node = records[i].addedNodes[j];
          if (node && node.nodeType === 1) scan(node);
        }
      }
    });
    observer.observe(document.documentElement, {
      childList: true,
      subtree: true
    });
  }
})();
</script>
'''
if footer.count("</body></html>") != 1:
    raise RuntimeError("Expected exactly one closing </body></html> in includes/after-footer.php.")
footer_new = footer.replace("</body></html>", phone_script + "\n</body></html>", 1)

updated["includes/head.php"] = head_new.encode("utf-8")
updated["includes/after-footer.php"] = footer_new.encode("utf-8")

# Preserve the exact pre-change bytes in the task artifact for rollback/audit.
for path, raw in originals.items():
    backup_path = art / ("backup-" + Path(path).name)
    backup_path.write_bytes(raw)

# Write only the two shared files. Roll back both if any write or verification fails.
written = []
try:
    for path in ["includes/head.php", "includes/after-footer.php"]:
        api.write_bytes(path, updated[path], create_parents=False)
        written.append(path)

    for path in written:
        actual = api.read_bytes(path)
        expected = updated[path]
        actual_sha = hashlib.sha256(actual).hexdigest()
        expected_sha = hashlib.sha256(expected).hexdigest()
        if actual != expected or actual_sha != expected_sha:
            raise RuntimeError(f"Post-write verification failed for {path}.")
        report["files"][path].update({
            "after_sha256": actual_sha,
            "after_bytes": len(actual),
            "readback_verified": True
        })

    # Confirm the patch markers appear exactly once after write.
    final_head = api.read_bytes("includes/head.php").decode("utf-8-sig", errors="replace")
    final_footer = api.read_bytes("includes/after-footer.php").decode("utf-8-sig", errors="replace")
    assert final_head.count(MARKERS["head"]) == 1
    assert final_footer.count(MARKERS["footer"]) == 1

    report["site_files_modified"] = True
    report["status"] = "success"
except Exception as exc:
    for path in reversed(written):
        try:
            api.write_bytes(path, originals[path], create_parents=False)
            restored = api.read_bytes(path)
            if restored != originals[path]:
                raise RuntimeError("Restored bytes do not match backup.")
        except Exception as rollback_exc:
            report["rollback_errors"].append({
                "path": path,
                "error_type": type(rollback_exc).__name__,
                "message": str(rollback_exc)[:300]
            })
    report["status"] = "failed"
    report["failure"] = {
        "error_type": type(exc).__name__,
        "message": str(exc)[:500]
    }
    raise
finally:
    (art / "site-global-phone-mask-background-fix.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

print("SITE_GLOBAL_PHONE_MASK_BACKGROUND_FIX=" + report["status"].upper())
print(json.dumps(report, ensure_ascii=False, indent=2))
