(function () {
  var root = document.getElementById("cmdk");
  var input = document.getElementById("cmdk-input");
  var list = document.getElementById("cmdk-list");
  var openBtns = document.querySelectorAll("[data-cmdk-open]");
  if (!root || !input || !list) return;

  var GROUPS = [
    { id: "desk", label: "Desk" },
    { id: "findings", label: "Findings" },
    { id: "books", label: "Books" },
    { id: "bind", label: "Bind" },
    { id: "more", label: "More" }
  ];

  var pages = [
    { href: "/file", title: "Desk file", aliases: "file paste books desk blotter", group: "desk", hint: "one paste, every live book" },
    { href: "/object", title: "Object panel", aliases: "knowledge panel nodes edges object paste", group: "desk", hint: "nodes and edges" },
    { href: "/house", title: "House", aliases: "desk names on house", group: "desk", hint: "this desk's names" },
    { href: "/ceded", title: "Ceded desk", aliases: "ceded states crin", group: "desk", hint: "this company's states" },
    { href: "/qusfi", title: "QUSFI LOC issuers", aliases: "qusfi aba loc bank schedule f confirmer", group: "desk", hint: "current hashed book" },
    { href: "/tree", title: "Control tree", aliases: "nic rssd parent fdic holding company palantir", group: "findings", hint: "RSSD parent" },
    { href: "/parent", title: "Ultimate parent", aliases: "gleif lei ultimate parent hop", group: "findings", hint: "GLEIF hop 2" },
    { href: "/mismatch", title: "Parent mismatch", aliases: "fdic gleif parent match mismatch finding", group: "findings", hint: "FDIC vs GLEIF" },
    { href: "/conflict", title: "CHIPS vs failed", aliases: "chips fdic failed conflict hvps", group: "findings", hint: "alive and closed" },
    { href: "/stale", title: "Pulse vs bound", aliases: "keep pulse stale current qusfi pdf hash", group: "findings", hint: "PDF hash" },
    { href: "/open", title: "OCC open vs QUSFI", aliases: "occ enforcement open termination action qusfi", group: "findings", hint: "open institution action" },
    { href: "/lei", title: "GLEIF LEI clock", aliases: "lei gleif issued lapsed registration status qusfi", group: "findings", hint: "ISSUED or LAPSED" },
    { href: "/exception", title: "GLEIF exception vs FDIC", aliases: "exception gleif reporting parent fdic named no_lei no_known_person", group: "findings", hint: "EXCEPTION or NAMED" },
    { href: "/uk", title: "UK provider Help vs Terms", aliases: "uk openai opco ireland help terms provider mismatch", group: "findings", hint: "MATCH or MISMATCH" },
    { href: "/inc", title: "Stripe Inc vs LLC", aliases: "stripe inc llc financial connections link conversion leftover", group: "findings", hint: "MATCH or MISMATCH" },
    { href: "/began", title: "Google header vs addendum", aliases: "google gcp incident began clock 0742 0741 j5ia5t9p3g9q5wi7r8ev", group: "findings", hint: "MATCH or MISMATCH" },
    { href: "/theraplay", title: "Thera-Play payable check", aliases: "theraplay thera-play oliver arkansas medicaid omig leie npi 1851558738", group: "findings", hint: "OPEN score 8" },
    { href: "/crin", title: "CRIN passport", aliases: "crin reinsurer reciprocal certified collateral 785 786", group: "books" },
    { href: "/jdx", title: "JDX reciprocal", aliases: "jdx cayman barbados bermuda reciprocal recapture 2026-17-L", group: "books" },
    { href: "/iid", title: "IID alien insurers", aliases: "iid alien lloyds syndicate surplus lines quarterly listing 870", group: "books" },
    { href: "/gsib", title: "FSB G-SIBs", aliases: "gsib fsb", group: "books" },
    { href: "/ires", title: "FSB insurer resolution", aliases: "ires fsb insurer", group: "books" },
    { href: "/pdeal", title: "NY Fed primary dealers", aliases: "pdeal primary dealer ny fed", group: "books" },
    { href: "/fail", title: "FDIC failed banks", aliases: "fail fdic closed charter", group: "books" },
    { href: "/chips", title: "CHIPS HVPS", aliases: "chips clearing house usd", group: "books" },
    { href: "/chaps", title: "CHAPS sterling HVPS", aliases: "chaps bank of england sterling", group: "books" },
    { href: "/mdb", title: "Basel 0% MDBs", aliases: "mdb basel cre20", group: "books" },
    { href: "/bind-room", title: "Bind Room", aliases: "bind paid 1750 officer pack", group: "bind", hint: "named check, billed" },
    { href: "/check", title: "Restraint feed", aliases: "feed fuse check", group: "bind" },
    { href: "/", title: "Overview", aliases: "home start", group: "more" },
    { href: "/verticals", title: "Verticals / industries", aliases: "vertical industry industries bind demo bind-room reinsurance clinical board fleet grid counsel insurance hiring court mortgage animal iacuc awa olaw", group: "more" },
    { href: "/demo/bind-room?domain=animal_welfare", title: "Animal welfare IACUC / AWA demo", aliases: "animal_welfare animal welfare iacuc awa olaw usda inspection", group: "more" },
    { href: "/trust/corrections", title: "Corrections ledger", aliases: "verra retired", group: "more" },
    { href: "/compliance/mandate-registry", title: "Mandate registry", aliases: "mandate compliance", group: "more" },
    { href: "/pricing", title: "Pricing", aliases: "fuse $49 paper check payout gate instant receipt", group: "more" },
    { href: "/docs", title: "Docs", aliases: "api", group: "more" },
    { href: "/liquidations", title: "Liquidations", aliases: "aave", group: "more" },
    { href: "/chain", title: "Receipt chain", aliases: "explorer hash ledger", group: "more" },
    { href: "/custody-graph", title: "Custody graph", aliases: "gotham palantir link-graph 123", group: "more" },
    { href: "/desk", title: "Analyst desk", aliases: "132 133 134 135 136 137 149 150 graph anomaly triage", group: "more" },
    { href: "/graph", title: "Link graph", aliases: "132 hops ingredient co_signer", group: "more" },
    { href: "/anomaly", title: "Anomaly dashboard", aliases: "133 sigma baseline", group: "more" },
    { href: "/triage", title: "Triage queue", aliases: "135 enrich disposition", group: "more" },
    { href: "/atlas", title: "ATLAS / DISARM tags", aliases: "136 137 technique", group: "more" },
    { href: "/rules", title: "No-code rules", aliases: "gate-rules block hold", group: "more" },
    { href: "/map", title: "Restraint map", aliases: "globe geo block", group: "more" },
    { href: "/v1-gauge", title: "V1 distance", aliases: "finality undo irreversibility", group: "more" },
    { href: "/counter-case", title: "Erra counter-case", aliases: "strawman steelman 109", group: "more" },
    { href: "/harm", title: "Harm syndromic", aliases: "asrs mishara 110", group: "more" },
    { href: "/harm-tiers", title: "Harm tiers", aliases: "thorn exact-match classifier provenance 120", group: "more" },
    { href: "/tns", title: "Trust & Safety", aliases: "abuse generated thorn 104", group: "more" },
    { href: "/kudurru", title: "Kudurru card", aliases: "streak watch glyph 129 131", group: "more" },
    { href: "/cases", title: "Case workspace", aliases: "triage investigation osint ach 134 135 143 146", group: "more" },
    { href: "/campaigns", title: "DISARM clusters", aliases: "disarm confounder fimi 137 144 149", group: "more" },
    { href: "/opsec", title: "OPSEC / canaries", aliases: "nsdd-298 honey 138 145", group: "more" },
    { href: "/ido", title: "Inbound / IDO", aliases: "pir inbound poisoning 139 140", group: "more" },
    { href: "/stix", title: "STIX export", aliases: "stix disarm atlas 141 147 taxii", group: "more" },
    { href: "/tlog", title: "Transparency log / C2PA", aliases: "rfc9162 gossip merkle 150 151", group: "more" },
    { href: "/step-up", title: "Verra step-up", aliases: "3ds2 frictionless challenge 121", group: "more" },
    { href: "/assumptions", title: "Named assumptions", aliases: "verified under_assumptions 122", group: "more" },
    { href: "/ledger", title: "Billing ledger", aliases: "idempotency 125", group: "more" },
    { href: "/calibration", title: "Calibration ledger", aliases: "brier metaculus 130", group: "more" },
    { href: "/erra-curve", title: "Erra threshold curve", aliases: "ores precision recall 118", group: "more" },
    { href: "/freshness", title: "Joint freshness", aliases: "hlc verra 111", group: "more" },
    { href: "/standing", title: "Evidentiary standing", aliases: "fre 902 17a-4 c2pa", group: "more" },
    { href: "/board", title: "Agent counts board", aliases: "cdpi leaderboard", group: "more" },
    { href: "/sports", title: "Sports / prediction blocks", aliases: "betting kalshi", group: "more" },
    { href: "/exposure", title: "Ungated exposure", aliases: "calculator cost", group: "more" },
    { href: "/sandbox", title: "Digital twin sandbox", aliases: "simulate twin", group: "more" },
    { href: "/companion", title: "Companion receipt check", aliases: "crisis ai", group: "more" },
    { href: "/dating", title: "Dating receipt check", aliases: "catfish", group: "more" },
    { href: "/ticker", title: "Dating receipt ticker", aliases: "catfish ticker", group: "more" },
    { href: "/wire", title: "Wire ticker", aliases: "reuters bloomberg docket naic", group: "more" },
    { href: "/legit", title: "Legit check", aliases: "streetwear resale", group: "more" },
    { href: "/worker", title: "Worker score", aliases: "gig warehouse", group: "more" },
    { href: "/wati", title: "WATI", aliases: "transparency employer", group: "more" },
    { href: "/radar", title: "Regulatory radar", aliases: "naic eu ai act", group: "more" },
    { href: "/shifts", title: "Shift anomaly", aliases: "hours schedule", group: "more" },
    { href: "/shadow", title: "Shadow audit", aliases: "employer policy", group: "more" },
    { href: "/research/liveness", title: "Liveness research", aliases: "deepfake", group: "more" },
    { href: "/listing-anomaly", title: "Listing price anomaly", aliases: "resale sigma", group: "more" },
    { href: "/parametric", title: "Parametric (none)", aliases: "insurance munich", group: "more" },
    { href: "/agents", title: "Agent DID", aliases: "did identity", group: "more" },
    { href: "/cdpi", title: "CDPI score", aliases: "bureau trust-record", group: "more" },
    { href: "/disputes", title: "Dispute a BLOCK", aliases: "fcra correction", group: "more" },
    { href: "/zk", title: "ZK linkage", aliases: "threshold proof", group: "more" },
    { href: "/agent-registration", title: "Agent registration spec", aliases: "adopters standard", group: "more" },
    { href: "/precedence", title: "Regulatory precedence", aliases: "naic iec 61511", group: "more" },
    { href: "/interlock", title: "IEC 61511 interlock", aliases: "proof-test sil write-block 119", group: "more" },
    { href: "/custody", title: "Chain of custody", aliases: "lineage genomics", group: "more" }
  ];

  var items = [];
  var active = 0;
  var lastFocus = null;

  function hay(p) {
    return (p.title + " " + (p.aliases || "") + " " + p.href).toLowerCase();
  }

  function matches(p, q) {
    if (!q) return p.group !== "more";
    return hay(p).indexOf(q) !== -1;
  }

  function filePaste(raw) {
    return {
      href: "/file?q=" + encodeURIComponent(raw),
      title: "File \u201c" + raw + "\u201d",
      hint: "all live books",
      group: "desk",
      filePaste: true
    };
  }

  function collect(raw) {
    var q = (raw || "").toLowerCase().trim();
    var out = [];
    if (raw && raw.charAt(0) !== "/") {
      out.push(filePaste(raw));
    }
    pages.filter(function (p) { return matches(p, q); }).forEach(function (p) {
      out.push(p);
    });
    return out;
  }

  function setActive(n) {
    if (!items.length) {
      active = 0;
      return;
    }
    active = (n + items.length) % items.length;
    var nodes = list.querySelectorAll("[data-cmdk-item]");
    nodes.forEach(function (el, i) {
      var on = i === active;
      el.classList.toggle("is-active", on);
      el.setAttribute("aria-selected", on ? "true" : "false");
      if (on) {
        el.scrollIntoView({ block: "nearest" });
        input.setAttribute("aria-activedescendant", el.id);
      }
    });
  }

  function paint(raw) {
    var rows = collect((raw || "").trim());
    items = rows;
    list.innerHTML = "";
    var lastGroup = null;
    var idx = 0;
    GROUPS.forEach(function (g) {
      var chunk = rows.filter(function (p) { return p.group === g.id; });
      if (!chunk.length) return;
      if (g.id !== lastGroup) {
        var h = document.createElement("div");
        h.className = "cmdk-group";
        h.textContent = g.label;
        h.setAttribute("role", "presentation");
        list.appendChild(h);
        lastGroup = g.id;
      }
      chunk.forEach(function (p) {
        var a = document.createElement("a");
        var i = idx;
        a.id = "cmdk-opt-" + i;
        a.href = p.href;
        a.className = "cmdk-item" + (p.filePaste ? " is-paste" : "");
        a.setAttribute("role", "option");
        a.setAttribute("data-cmdk-item", "1");
        a.setAttribute("aria-selected", "false");
        var title = document.createElement("span");
        title.className = "cmdk-item-title";
        title.textContent = p.title;
        a.appendChild(title);
        if (p.hint) {
          var hint = document.createElement("span");
          hint.className = "cmdk-item-hint";
          hint.textContent = p.hint;
          a.appendChild(hint);
        }
        a.addEventListener("mousemove", function () { setActive(i); });
        a.addEventListener("click", function () { close(); });
        list.appendChild(a);
        idx += 1;
      });
    });
    if (!rows.length) {
      var empty = document.createElement("p");
      empty.className = "cmdk-empty";
      empty.textContent = "No jump.";
      list.appendChild(empty);
    }
    setActive(0);
  }

  function open() {
    lastFocus = document.activeElement;
    root.hidden = false;
    document.body.classList.add("cmdk-open");
    input.value = "";
    paint("");
    input.focus();
  }

  function close() {
    if (root.hidden) return;
    root.hidden = true;
    document.body.classList.remove("cmdk-open");
    input.removeAttribute("aria-activedescendant");
    if (lastFocus && typeof lastFocus.focus === "function") lastFocus.focus();
  }

  function go() {
    if (!items.length) return;
    var href = items[active] && items[active].href;
    if (!href) return;
    close();
    window.location.href = href;
  }

  function typingTarget(el) {
    if (!el || el === document.body) return false;
    var tag = (el.tagName || "").toLowerCase();
    if (tag === "input" || tag === "textarea" || tag === "select") return true;
    return !!el.isContentEditable;
  }

  document.addEventListener("keydown", function (e) {
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
      e.preventDefault();
      if (root.hidden) open(); else close();
      return;
    }
    if (e.key === "/" && !e.metaKey && !e.ctrlKey && !e.altKey && root.hidden && !typingTarget(e.target)) {
      e.preventDefault();
      open();
      return;
    }
    if (root.hidden) return;
    if (e.key === "Escape") {
      e.preventDefault();
      close();
      return;
    }
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setActive(active + 1);
      return;
    }
    if (e.key === "ArrowUp") {
      e.preventDefault();
      setActive(active - 1);
      return;
    }
    if (e.key === "Home") {
      e.preventDefault();
      setActive(0);
      return;
    }
    if (e.key === "End") {
      e.preventDefault();
      setActive(items.length - 1);
      return;
    }
    if (e.key === "Enter") {
      e.preventDefault();
      go();
    }
  });

  input.addEventListener("input", function () { paint(input.value); });
  root.querySelector("[data-cmdk-close]").addEventListener("click", close);
  openBtns.forEach(function (btn) {
    btn.addEventListener("click", function (e) {
      e.preventDefault();
      if (root.hidden) open(); else close();
    });
  });

  var mac = /Mac|iPhone|iPad/.test(navigator.platform);
  document.querySelectorAll("[data-cmdk-hotkey]").forEach(function (el) {
    el.textContent = mac ? "\u2318K" : "Ctrl+K";
  });
})();
