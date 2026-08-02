const PANEL = "entity-exposer-panel";

class EntityExposerPanel extends HTMLElement {
  static get properties() {
    return {
      hass: { type: Object },
      narrow: { type: Boolean },
      panel: { type: Object },
    };
  }

  constructor() {
    super();
    this.hass = undefined;
    this.narrow = false;
    this.panel = undefined;
    this._entities = [];
    this._targets = [];
    this._loading = true;
    this._error = null;
    this._search = "";
    this._domainFilter = "";
    this._areaFilter = "";
    this._exposureFilter = "";
    this._exposureTarget = "";
    this._sortBy = "area";
    this._sortDir = "asc";
    this._selected = new Set();
    this._pending = new Set();
    this._scrollY = 0;
  }

  connectedCallback() {
    this._loadData();
  }

  set hass(hass) {
    this._hass = hass;
    if (this.isConnected && !this._loading && this._entities.length === 0) {
      this._loadData();
    }
  }

  get hass() {
    return this._hass;
  }

  _saveScroll() {
    this._scrollY = window.scrollY || document.documentElement.scrollTop || 0;
  }

  _restoreScroll() {
    const y = this._scrollY;
    requestAnimationFrame(() => {
      window.scrollTo(0, y);
    });
  }

  async _call(type, extra = {}) {
    return this.hass.callWS({ type, ...extra });
  }

  async _loadData({ soft = false } = {}) {
    if (!this.hass) return;
    this._saveScroll();
    if (!soft) {
      this._loading = true;
      this._error = null;
      this._render();
    }
    try {
      const result = await this._call("entity_exposer/list");
      this._entities = result.entities || [];
      this._targets = result.targets || [];
      this._error = null;
    } catch (err) {
      this._error = err.message || String(err);
    } finally {
      this._loading = false;
      this._render();
      if (soft) this._restoreScroll();
    }
  }

  _availableTargets() {
    return this._targets.filter((t) => t.available);
  }

  _entityExposure(entity, targetId) {
    if (targetId) {
      const info = entity.targets?.[targetId];
      return info?.exposed === true;
    }
    return this._availableTargets().some(
      (t) => entity.targets?.[t.id]?.exposed === true,
    );
  }

  _filteredEntities() {
    const search = this._search.toLowerCase();
    let list = this._entities.filter((entity) => {
      if (this._domainFilter && entity.domain !== this._domainFilter)
        return false;
      if (this._areaFilter && (entity.area || "") !== this._areaFilter)
        return false;
      if (this._exposureFilter) {
        const exposed = this._entityExposure(entity, this._exposureTarget);
        if (this._exposureFilter === "exposed" && !exposed) return false;
        if (this._exposureFilter === "hidden" && exposed) return false;
      }
      if (!search) return true;
      const haystack = [
        entity.entity_id,
        entity.friendly_name,
        entity.area,
        entity.device,
      ]
        .filter(Boolean)
        .join(" ")
        .toLowerCase();
      return haystack.includes(search);
    });

    const dir = this._sortDir === "desc" ? -1 : 1;
    const sortBy = this._sortBy;
    list = [...list].sort((a, b) => {
      let cmp = 0;
      if (sortBy === "name") {
        cmp = (a.friendly_name || "").localeCompare(b.friendly_name || "");
      } else if (sortBy === "domain") {
        cmp = (a.domain || "").localeCompare(b.domain || "");
      } else if (sortBy === "exposed") {
        const ae = this._entityExposure(a, this._exposureTarget) ? 1 : 0;
        const be = this._entityExposure(b, this._exposureTarget) ? 1 : 0;
        cmp = ae - be;
      } else {
        cmp = (a.area || "").localeCompare(b.area || "");
        if (cmp === 0) {
          cmp = (a.friendly_name || "").localeCompare(b.friendly_name || "");
        }
      }
      return cmp * dir;
    });

    return list;
  }

  _domains() {
    return [...new Set(this._entities.map((e) => e.domain))].sort();
  }

  _areas() {
    return [
      ...new Set(this._entities.map((e) => e.area).filter(Boolean)),
    ].sort();
  }

  _toggleSelect(entityId, checked) {
    this._saveScroll();
    if (checked) this._selected.add(entityId);
    else this._selected.delete(entityId);
    this._render();
    this._restoreScroll();
  }

  _toggleSelectAll(checked) {
    this._saveScroll();
    this._selected.clear();
    if (checked) {
      this._filteredEntities().forEach((e) => this._selected.add(e.entity_id));
    }
    this._render();
    this._restoreScroll();
  }

  _applyLocalExposure(entityIds, targets, shouldExpose) {
    const idSet = new Set(entityIds);
    this._entities = this._entities.map((entity) => {
      if (!idSet.has(entity.entity_id)) return entity;
      const nextTargets = { ...entity.targets };
      for (const targetId of targets) {
        const prev = nextTargets[targetId] || {};
        nextTargets[targetId] = {
          ...prev,
          exposed: shouldExpose,
          source: "explicit",
        };
      }
      return { ...entity, targets: nextTargets };
    });
  }

  async _setExposure(entityIds, targets, shouldExpose) {
    const key = `${entityIds.join(",")}:${targets.join(",")}:${shouldExpose}`;
    this._saveScroll();
    this._pending.add(key);
    this._applyLocalExposure(entityIds, targets, shouldExpose);
    this._error = null;
    this._render();
    this._restoreScroll();
    try {
      await this._call("entity_exposer/set", {
        entity_ids: entityIds,
        targets,
        should_expose: shouldExpose,
      });
      // Soft refresh keeps the table visible and restores scroll.
      await this._loadData({ soft: true });
    } catch (err) {
      this._error = err.message || String(err);
      await this._loadData({ soft: true });
    } finally {
      this._pending.delete(key);
      this._render();
      this._restoreScroll();
    }
  }

  async _toggleEntity(entity, targetId, shouldExpose) {
    await this._setExposure([entity.entity_id], [targetId], shouldExpose);
  }

  async _bulkAction(targets, shouldExpose) {
    if (!this._selected.size) return;
    await this._setExposure([...this._selected], targets, shouldExpose);
    this._selected.clear();
  }

  _setSort(column) {
    this._saveScroll();
    if (this._sortBy === column) {
      this._sortDir = this._sortDir === "asc" ? "desc" : "asc";
    } else {
      this._sortBy = column;
      this._sortDir = column === "exposed" ? "desc" : "asc";
    }
    this._render();
    this._restoreScroll();
  }

  _sortIndicator(column) {
    if (this._sortBy !== column) return "";
    return this._sortDir === "asc" ? " ▲" : " ▼";
  }

  _renderBadge(exposed, source) {
    if (exposed === null || exposed === undefined)
      return `<span class="badge unknown">—</span>`;
    const label = exposed ? "Yes" : "No";
    const cls = exposed ? "yes" : "no";
    const hint =
      source === "default"
        ? " (default)"
        : source === "filter"
          ? ""
          : " (explicit)";
    return `<span class="badge ${cls}" title="${source}${hint}">${label}</span>`;
  }

  _escape(value) {
    return String(value ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  _render() {
    const filtered = this._filteredEntities();
    const targets = this._availableTargets();
    const allSelected =
      filtered.length > 0 &&
      filtered.every((e) => this._selected.has(e.entity_id));

    this.innerHTML = `
      <style>
        :host { display: block; padding: 16px 24px 32px; color: var(--primary-text-color); }
        h1 { font-size: 24px; font-weight: 500; margin: 0 0 8px; }
        .subtitle { color: var(--secondary-text-color); margin-bottom: 20px; }
        .toolbar { display: flex; flex-wrap: wrap; gap: 12px; margin-bottom: 16px; align-items: center; }
        .toolbar input, .toolbar select {
          background: var(--card-background-color);
          color: var(--primary-text-color);
          border: 1px solid var(--divider-color);
          border-radius: 8px;
          padding: 8px 12px;
          min-width: 160px;
        }
        .toolbar button {
          border: none; border-radius: 8px; padding: 8px 14px; cursor: pointer;
          background: var(--primary-color); color: var(--text-primary-color, #fff);
        }
        .toolbar button.secondary { background: var(--secondary-background-color); color: var(--primary-text-color); }
        .toolbar button:disabled { opacity: 0.5; cursor: not-allowed; }
        .bulk { display: flex; gap: 8px; flex-wrap: wrap; }
        .status { margin-bottom: 12px; }
        .status .target {
          display: inline-flex; align-items: center; gap: 6px;
          margin-right: 16px; color: var(--secondary-text-color);
        }
        .dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; }
        .dot.ok { background: var(--success-color, #4caf50); }
        .dot.off { background: var(--error-color, #f44336); }
        table { width: 100%; border-collapse: collapse; background: var(--card-background-color); border-radius: 12px; overflow: hidden; }
        th, td { padding: 10px 12px; text-align: left; border-bottom: 1px solid var(--divider-color); }
        th { font-size: 12px; text-transform: uppercase; letter-spacing: 0.04em; color: var(--secondary-text-color); }
        th.sortable { cursor: pointer; user-select: none; }
        th.sortable:hover { color: var(--primary-text-color); }
        tr:hover td { background: rgba(var(--rgb-primary-color, 3, 169, 244), 0.06); }
        .entity-name { font-weight: 500; }
        .entity-id { font-size: 12px; color: var(--secondary-text-color); }
        .badge { display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 12px; font-weight: 600; }
        .badge.yes { background: rgba(76, 175, 80, 0.15); color: #4caf50; }
        .badge.no { background: rgba(244, 67, 54, 0.12); color: #f44336; }
        .badge.unknown { background: var(--secondary-background-color); color: var(--secondary-text-color); }
        .toggle-btn {
          border: 1px solid var(--divider-color); background: transparent; color: var(--primary-text-color);
          border-radius: 8px; padding: 4px 10px; cursor: pointer; font-size: 12px;
        }
        .toggle-btn:hover { border-color: var(--primary-color); color: var(--primary-color); }
        .toggle-btn:disabled { opacity: 0.5; cursor: wait; }
        .empty, .error, .loading { padding: 24px; text-align: center; color: var(--secondary-text-color); }
        .error { color: var(--error-color); }
        .meta { color: var(--secondary-text-color); font-size: 13px; margin-bottom: 8px; }
        @media (max-width: 900px) {
          table, thead, tbody, th, td, tr { display: block; }
          thead { display: none; }
          tr { margin-bottom: 12px; border: 1px solid var(--divider-color); border-radius: 8px; }
          td { border: none; padding: 6px 12px; }
          td::before { content: attr(data-label); font-weight: 600; display: inline-block; width: 110px; color: var(--secondary-text-color); }
        }
      </style>

      <h1>Entity Exposer</h1>
      <div class="subtitle">Manage from one place which entities are visible in Google Home and HomeKit.</div>

      <div class="status">
        ${this._targets
          .map(
            (t) => `
          <span class="target">
            <span class="dot ${t.available ? "ok" : "off"}"></span>
            ${this._escape(t.display_name)}${t.backend ? ` (${this._escape(t.backend)})` : ""}${!t.available ? " (unavailable)" : ""}
          </span>`,
          )
          .join("")}
      </div>

      <div class="toolbar">
        <input type="search" placeholder="Search..." value="${this._escape(this._search)}" id="search" />
        <select id="domainFilter">
          <option value="">All domains</option>
          ${this._domains()
            .map(
              (d) =>
                `<option value="${this._escape(d)}" ${this._domainFilter === d ? "selected" : ""}>${this._escape(d)}</option>`,
            )
            .join("")}
        </select>
        <select id="areaFilter">
          <option value="">All areas</option>
          ${this._areas()
            .map(
              (a) =>
                `<option value="${this._escape(a)}" ${this._areaFilter === a ? "selected" : ""}>${this._escape(a)}</option>`,
            )
            .join("")}
        </select>
        <select id="exposureFilter">
          <option value="" ${this._exposureFilter === "" ? "selected" : ""}>All exposure</option>
          <option value="exposed" ${this._exposureFilter === "exposed" ? "selected" : ""}>Exposed</option>
          <option value="hidden" ${this._exposureFilter === "hidden" ? "selected" : ""}>Not exposed</option>
        </select>
        ${
          targets.length > 1
            ? `<select id="exposureTarget">
                <option value="" ${this._exposureTarget === "" ? "selected" : ""}>Any target</option>
                ${targets
                  .map(
                    (t) =>
                      `<option value="${this._escape(t.id)}" ${this._exposureTarget === t.id ? "selected" : ""}>${this._escape(t.display_name)}</option>`,
                  )
                  .join("")}
              </select>`
            : ""
        }
        <select id="sortBy">
          <option value="area" ${this._sortBy === "area" ? "selected" : ""}>Sort: Area</option>
          <option value="name" ${this._sortBy === "name" ? "selected" : ""}>Sort: Name</option>
          <option value="domain" ${this._sortBy === "domain" ? "selected" : ""}>Sort: Domain</option>
          <option value="exposed" ${this._sortBy === "exposed" ? "selected" : ""}>Sort: Exposure</option>
        </select>
        <button class="secondary" id="sortDir" title="Toggle sort direction">${this._sortDir === "asc" ? "Asc ▲" : "Desc ▼"}</button>
        <button class="secondary" id="refresh">Refresh</button>
      </div>

      ${
        this._selected.size
          ? `<div class="toolbar bulk">
              <span>${this._selected.size} selected</span>
              ${targets
                .map(
                  (t) => `
                <button data-bulk="${t.id}" data-expose="true">Expose → ${this._escape(t.display_name)}</button>
                <button class="secondary" data-bulk="${t.id}" data-expose="false">Hide → ${this._escape(t.display_name)}</button>`,
                )
                .join("")}
              ${
                targets.length > 1
                  ? `<button data-bulk="all" data-expose="true">Expose → all</button>
                     <button class="secondary" data-bulk="all" data-expose="false">Hide → all</button>`
                  : ""
              }
            </div>`
          : ""
      }

      ${
        this._error
          ? `<div class="error">${this._escape(this._error)}</div>`
          : ""
      }

      ${
        this._loading
          ? `<div class="loading">Loading...</div>`
          : filtered.length === 0
            ? `<div class="empty">No entities found.</div>`
            : `<div class="meta">${filtered.length} entit${filtered.length === 1 ? "y" : "ies"}</div>
                <div style="overflow-x:auto">
                  <table>
                    <thead>
                      <tr>
                        <th><input type="checkbox" id="selectAll" ${allSelected ? "checked" : ""} /></th>
                        <th class="sortable" data-sort="name">Entity${this._sortIndicator("name")}</th>
                        <th class="sortable" data-sort="area">Area${this._sortIndicator("area")}</th>
                        <th class="sortable" data-sort="domain">Domain${this._sortIndicator("domain")}</th>
                        ${targets
                          .map(
                            (t) =>
                              `<th class="sortable" data-sort="exposed" data-target="${this._escape(t.id)}">${this._escape(t.display_name)}${this._sortBy === "exposed" && (this._exposureTarget === t.id || (!this._exposureTarget && targets.length === 1)) ? this._sortIndicator("exposed") : this._sortBy === "exposed" && !this._exposureTarget ? this._sortIndicator("exposed") : ""}</th>`,
                          )
                          .join("")}
                      </tr>
                    </thead>
                    <tbody>
                      ${filtered
                        .map((entity) => {
                          const selected = this._selected.has(entity.entity_id);
                          const pending = [...this._pending].some((k) => {
                            const [ids] = k.split(":");
                            return ids.split(",").includes(entity.entity_id);
                          });
                          return `<tr>
                            <td data-label="">
                              <input type="checkbox" data-entity="${this._escape(entity.entity_id)}" ${selected ? "checked" : ""} />
                            </td>
                            <td data-label="Entity">
                              <div class="entity-name">${this._escape(entity.friendly_name)}</div>
                              <div class="entity-id">${this._escape(entity.entity_id)}</div>
                            </td>
                            <td data-label="Area">${this._escape(entity.area || "—")}</td>
                            <td data-label="Domain">${this._escape(entity.domain)}</td>
                            ${targets
                              .map((t) => {
                                const info = entity.targets[t.id] || {};
                                const exposed = info.exposed;
                                const source = info.source || "unknown";
                                return `<td data-label="${this._escape(t.display_name)}">
                                  ${this._renderBadge(exposed, source)}
                                  <button class="toggle-btn" data-entity="${this._escape(entity.entity_id)}" data-target="${this._escape(t.id)}" data-expose="${!exposed}" ${pending ? "disabled" : ""}>
                                    ${exposed ? "Hide" : "Expose"}
                                  </button>
                                </td>`;
                              })
                              .join("")}
                          </tr>`;
                        })
                        .join("")}
                    </tbody>
                  </table>
                </div>`
      }
    `;

    this.querySelector("#search")?.addEventListener("input", (ev) => {
      this._saveScroll();
      this._search = ev.target.value;
      this._render();
      this._restoreScroll();
    });
    this.querySelector("#domainFilter")?.addEventListener("change", (ev) => {
      this._saveScroll();
      this._domainFilter = ev.target.value;
      this._render();
      this._restoreScroll();
    });
    this.querySelector("#areaFilter")?.addEventListener("change", (ev) => {
      this._saveScroll();
      this._areaFilter = ev.target.value;
      this._render();
      this._restoreScroll();
    });
    this.querySelector("#exposureFilter")?.addEventListener("change", (ev) => {
      this._saveScroll();
      this._exposureFilter = ev.target.value;
      this._render();
      this._restoreScroll();
    });
    this.querySelector("#exposureTarget")?.addEventListener("change", (ev) => {
      this._saveScroll();
      this._exposureTarget = ev.target.value;
      this._render();
      this._restoreScroll();
    });
    this.querySelector("#sortBy")?.addEventListener("change", (ev) => {
      this._saveScroll();
      this._sortBy = ev.target.value;
      this._render();
      this._restoreScroll();
    });
    this.querySelector("#sortDir")?.addEventListener("click", () => {
      this._saveScroll();
      this._sortDir = this._sortDir === "asc" ? "desc" : "asc";
      this._render();
      this._restoreScroll();
    });
    this.querySelector("#refresh")?.addEventListener("click", () =>
      this._loadData(),
    );
    this.querySelector("#selectAll")?.addEventListener("change", (ev) =>
      this._toggleSelectAll(ev.target.checked),
    );

    this.querySelectorAll("th.sortable").forEach((th) => {
      th.addEventListener("click", () => {
        const column = th.dataset.sort;
        if (column === "exposed" && th.dataset.target) {
          this._exposureTarget = th.dataset.target;
        }
        this._setSort(column);
      });
    });

    this.querySelectorAll("input[data-entity]").forEach((el) => {
      el.addEventListener("change", (ev) =>
        this._toggleSelect(ev.target.dataset.entity, ev.target.checked),
      );
    });

    this.querySelectorAll("button[data-entity][data-target]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const entity = this._entities.find(
          (e) => e.entity_id === btn.dataset.entity,
        );
        if (!entity) return;
        await this._toggleEntity(
          entity,
          btn.dataset.target,
          btn.dataset.expose === "true",
        );
      });
    });

    this.querySelectorAll("button[data-bulk]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const shouldExpose = btn.dataset.expose === "true";
        const bulk = btn.dataset.bulk;
        const targetIds = bulk === "all" ? targets.map((t) => t.id) : [bulk];
        await this._bulkAction(targetIds, shouldExpose);
      });
    });
  }
}

customElements.define(PANEL, EntityExposerPanel);
