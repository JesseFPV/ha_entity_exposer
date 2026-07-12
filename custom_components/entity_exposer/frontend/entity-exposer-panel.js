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
    this._selected = new Set();
    this._pending = new Set();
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

  async _call(type, extra = {}) {
    return this.hass.callWS({ type, ...extra });
  }

  async _loadData() {
    if (!this.hass) return;
    this._loading = true;
    this._error = null;
    this._render();
    try {
      const result = await this._call("entity_exposer/list");
      this._entities = result.entities || [];
      this._targets = result.targets || [];
    } catch (err) {
      this._error = err.message || String(err);
    } finally {
      this._loading = false;
      this._render();
    }
  }

  _availableTargets() {
    return this._targets.filter((t) => t.available);
  }

  _filteredEntities() {
    const search = this._search.toLowerCase();
    return this._entities.filter((entity) => {
      if (this._domainFilter && entity.domain !== this._domainFilter)
        return false;
      if (this._areaFilter && (entity.area || "") !== this._areaFilter)
        return false;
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
    if (checked) this._selected.add(entityId);
    else this._selected.delete(entityId);
    this._render();
  }

  _toggleSelectAll(checked) {
    this._selected.clear();
    if (checked) {
      this._filteredEntities().forEach((e) => this._selected.add(e.entity_id));
    }
    this._render();
  }

  async _setExposure(entityIds, targets, shouldExpose) {
    const key = `${entityIds.join(",")}:${targets.join(",")}:${shouldExpose}`;
    this._pending.add(key);
    this._render();
    try {
      await this._call("entity_exposer/set", {
        entity_ids: entityIds,
        targets,
        should_expose: shouldExpose,
      });
      await this._loadData();
    } catch (err) {
      this._error = err.message || String(err);
      this._render();
    } finally {
      this._pending.delete(key);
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

  _renderBadge(exposed, source) {
    if (exposed === null || exposed === undefined)
      return `<span class="badge unknown">—</span>`;
    const label = exposed ? "Ja" : "Nee";
    const cls = exposed ? "yes" : "no";
    const hint =
      source === "default"
        ? " (standaard)"
        : source === "filter"
          ? ""
          : " (expliciet)";
    return `<span class="badge ${cls}" title="${source}${hint}">${label}</span>`;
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
        .empty, .error, .loading { padding: 24px; text-align: center; color: var(--secondary-text-color); }
        .error { color: var(--error-color); }
        @media (max-width: 900px) {
          table, thead, tbody, th, td, tr { display: block; }
          thead { display: none; }
          tr { margin-bottom: 12px; border: 1px solid var(--divider-color); border-radius: 8px; }
          td { border: none; padding: 6px 12px; }
          td::before { content: attr(data-label); font-weight: 600; display: inline-block; width: 110px; color: var(--secondary-text-color); }
        }
      </style>

      <h1>Entity Exposer</h1>
      <div class="subtitle">Beheer vanuit één plek welke entities zichtbaar zijn in Google Home en HomeKit.</div>

      <div class="status">
        ${this._targets
          .map(
            (t) => `
          <span class="target">
            <span class="dot ${t.available ? "ok" : "off"}"></span>
            ${t.display_name}${t.backend ? ` (${t.backend})` : ""}${!t.available ? " (niet beschikbaar)" : ""}
          </span>`,
          )
          .join("")}
      </div>

      <div class="toolbar">
        <input type="search" placeholder="Zoeken..." value="${this._search}" id="search" />
        <select id="domainFilter">
          <option value="">Alle domeinen</option>
          ${this._domains()
            .map(
              (d) =>
                `<option value="${d}" ${this._domainFilter === d ? "selected" : ""}>${d}</option>`,
            )
            .join("")}
        </select>
        <select id="areaFilter">
          <option value="">Alle ruimtes</option>
          ${this._areas()
            .map(
              (a) =>
                `<option value="${a}" ${this._areaFilter === a ? "selected" : ""}>${a}</option>`,
            )
            .join("")}
        </select>
        <button class="secondary" id="refresh">Vernieuwen</button>
      </div>

      ${
        this._selected.size
          ? `<div class="toolbar bulk">
              <span>${this._selected.size} geselecteerd</span>
              ${targets
                .map(
                  (t) => `
                <button data-bulk="${t.id}" data-expose="true">Exposen → ${t.display_name}</button>
                <button class="secondary" data-bulk="${t.id}" data-expose="false">Verbergen → ${t.display_name}</button>`,
                )
                .join("")}
              ${
                targets.length > 1
                  ? `<button data-bulk="all" data-expose="true">Exposen → alles</button>
                     <button class="secondary" data-bulk="all" data-expose="false">Verbergen → alles</button>`
                  : ""
              }
            </div>`
          : ""
      }

      ${
        this._loading
          ? `<div class="loading">Laden...</div>`
          : this._error
            ? `<div class="error">${this._error}</div>`
            : filtered.length === 0
              ? `<div class="empty">Geen entities gevonden.</div>`
              : `<div style="overflow-x:auto">
                  <table>
                    <thead>
                      <tr>
                        <th><input type="checkbox" id="selectAll" ${allSelected ? "checked" : ""} /></th>
                        <th>Entity</th>
                        <th>Ruimte</th>
                        <th>Domein</th>
                        ${targets.map((t) => `<th>${t.display_name}</th>`).join("")}
                      </tr>
                    </thead>
                    <tbody>
                      ${filtered
                        .map((entity) => {
                          const selected = this._selected.has(entity.entity_id);
                          return `<tr>
                            <td data-label="">
                              <input type="checkbox" data-entity="${entity.entity_id}" ${selected ? "checked" : ""} />
                            </td>
                            <td data-label="Entity">
                              <div class="entity-name">${entity.friendly_name}</div>
                              <div class="entity-id">${entity.entity_id}</div>
                            </td>
                            <td data-label="Ruimte">${entity.area || "—"}</td>
                            <td data-label="Domein">${entity.domain}</td>
                            ${targets
                              .map((t) => {
                                const info = entity.targets[t.id] || {};
                                const exposed = info.exposed;
                                const source = info.source || "unknown";
                                return `<td data-label="${t.display_name}">
                                  ${this._renderBadge(exposed, source)}
                                  <button class="toggle-btn" data-entity="${entity.entity_id}" data-target="${t.id}" data-expose="${!exposed}">
                                    ${exposed ? "Verbergen" : "Exposen"}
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
      this._search = ev.target.value;
      this._render();
    });
    this.querySelector("#domainFilter")?.addEventListener("change", (ev) => {
      this._domainFilter = ev.target.value;
      this._render();
    });
    this.querySelector("#areaFilter")?.addEventListener("change", (ev) => {
      this._areaFilter = ev.target.value;
      this._render();
    });
    this.querySelector("#refresh")?.addEventListener("click", () =>
      this._loadData(),
    );
    this.querySelector("#selectAll")?.addEventListener("change", (ev) =>
      this._toggleSelectAll(ev.target.checked),
    );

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
