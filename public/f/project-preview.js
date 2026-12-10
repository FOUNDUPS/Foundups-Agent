// Editorial skins only. The host supplies an already resolved public row and
// the same scoped discovery path or membership gate it uses for navigation.
(() => {
  const profiles = {
    gotjunk_001: {
      playCard: true,
      ink: "#a6e28c", wash: "#1a301e", category: "Pickup",
      headline: "What needs to go?",
      copy: "Start with a photo of the things you want collected. Compare quotes before choosing a pickup time.",
      path: "M8 36h34V14H8z M42 22h10l8 10v4H42 M14 36a5 5 0 1 0 10 0a5 5 0 1 0-10 0 M45 36a5 5 0 1 0 10 0a5 5 0 1 0-10 0 M16 24h17 M24 17v14"
    },
    kosei: {
      playCard: true,
      ink: "#ffc0e1", wash: "#352039", category: "Publishing",
      headline: "Plan your next post",
      copy: "Bring a topic, draft a post and choose when to share it. Review the plan before anything goes out.",
      path: "M9 12h45v31H9z M9 21h45 M20 8v8 M43 8v8 M18 28h7 M31 28h7 M18 35h7 M31 35h15"
    },
    holoindex_prod_01: {
      playCard: true,
      ink: "#a7dfff", wash: "#18283b", category: "Search",
      headline: "Follow a thread through the code",
      copy: "Look for a concept in the public overview and see how HoloIndex connects related code and documentation.",
      path: "M42 23a16 16 0 1 0-32 0a16 16 0 1 0 32 0 M38 35l13 10 M17 27l9-10 9 9 M26 17v14"
    },
    esingularity_001: {
      playCard: true,
      ink: "#ffd297", wash: "#382819", category: "Community",
      headline: "A future for the onsen",
      copy: "Explore the proposal for Sukatto Land Kuzuryu in Fukui, where a community bath could share a home with classrooms and local computing.",
      path: "M6 28q26 34 52 0z M20 22c-9-7 8-9 0-17 M32 22c-9-7 8-9 0-17 M44 22c-9-7 8-9 0-17"
    },
    move2japan: {
      ink: "#9ee5d8", wash: "#16312c", category: "Housing",
      headline: "Find a home in Fukui",
      copy: "Explore the listings by location and plot size. Open the original source for details about a particular house.",
      path: "M6 24L32 5l26 19 M13 20v23h38V20 M26 43V28h12v15"
    },
    classaction: {
      ink: "#f8d67f", wash: "#322b1e", category: "Public documents",
      headline: "Read the source material",
      copy: "Open the public documents in the Mall Canvas. Private team files and case intake are unavailable here.",
      path: "M14 6h27l10 10v29H14z M41 6v10h10 M22 23h19 M22 30h19 M22 37h11"
    },
    hpc: {
      ink: "#ffb3a9", wash: "#3d201f", category: "Independent satire",
      headline: "Watch the commentary",
      copy: "Browse the video collection and follow the links to Vote’s congressional directory. This independent project is not affiliated with or endorsed by Hasan Piker.",
      path: "M9 17h13L49 6v35L22 30H9z M16 30l5 13h8l-5-12 M55 17q7 6 0 13"
    },
  };

  window.attachProjectPreview = (host, item, discovery, fallback) => {
    if (!host || !Object.hasOwn(profiles, item.foundup_id) ||
        typeof window.HTMLDialogElement?.prototype.showModal !== 'function') return;
    const profile = profiles[item.foundup_id];
    // Preserve explicit scoped routes. Only these reviewed read-only Play
    // cards may use the shared portal helper. Never infer an app or tenant.
    const destination = discovery || (profile.playCard &&
      window.mallVideoProjection?.memberPortalUrl?.(item.foundup_id)) || fallback;
    const name = item.display_name || item.foundup_id;
    const trigger = document.createElement('button');
    trigger.type = 'button';
    trigger.className = 'project-preview-button';
    trigger.setAttribute('aria-haspopup', 'dialog');
    trigger.setAttribute('aria-label', 'Preview ' + name);
    trigger.textContent = 'Preview';
    trigger.style.setProperty('--preview-ink', profile.ink);
    trigger.onclick = () => {
      const dialog = document.createElement('dialog');
      dialog.className = 'project-preview';
      dialog.setAttribute('aria-labelledby', 'project-preview-name');
      dialog.style.setProperty('--preview-ink', profile.ink);
      dialog.style.setProperty('--preview-wash', profile.wash);
      dialog.innerHTML = `
        <button type="button" autofocus aria-label="Close preview">×</button>
        <svg viewBox="0 0 64 50" aria-hidden="true"><path/></svg>
        <small></small><h2 id="project-preview-name"></h2>
        <strong></strong><p></p><a>Enter Play FoundUps →</a>`;
      dialog.querySelector('path').setAttribute('d', profile.path);
      dialog.querySelector('small').textContent = profile.category;
      dialog.querySelector('h2').textContent = name;
      dialog.querySelector('strong').textContent = profile.headline;
      dialog.querySelector('p').textContent = profile.copy;
      dialog.querySelector('a').href = destination;
      dialog.querySelector('button').onclick = () => dialog.close();
      dialog.onclose = () => {
        dialog.remove();
        trigger.focus({ preventScroll: true });
      };
      document.body.append(dialog);
      dialog.showModal();
    };
    host.append(trigger);
  };
})();
