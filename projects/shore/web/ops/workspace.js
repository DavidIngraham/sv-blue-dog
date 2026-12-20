// Identical chart workspace for hosted stations and the isolated browser.
export const workspace = (readOnly, demo) => `
    <header id="top">
      <div class="brand"><img alt="" src="${new URL("../brand/ink/blue-dog-small-white.svg", import.meta.url).href}" /><b>SV Blue Dog</b></div>
      <span
        class="badge" id="environment"
        tabindex="0"
        data-tip="Station environment"
        ><i data-i="cube"></i><span></span></span
      >
      <nav id="views" aria-label="Workspaces">
        ${
          readOnly
            ? `<span id="watch-name">River Watch</span>`
            : `<button data-view="ops" data-tip="Fleet, chart and vessel instruments">
          <i data-i="fleet"></i>Operations
        </button>
        <button
          data-view="plan"
          data-tip="Persistent chart objects and mission planning"
        >
          <i data-i="edit"></i>Planning
        </button>`
        }
        ${demo && !readOnly ? `<button
          data-view="sim"
          data-tip="Dock simulated truth and scenario controls beside operations"
        >
          <i data-i="cube"></i>Simulation
        </button>` : ""}
      </nav>
      <div class="flex"></div>
      ${readOnly ? "" : `<button id="hold-passage" disabled data-tip="Review an interruption for the focused vessel only">Hold</button>`}
      ${readOnly ? `` : `<button id="access" data-tip="Vessel records, station tools and account"><i data-i="dial"></i><span></span></button>`}<button id="mode" data-tip="Jump to the latest reports">
        <b></b><span>NOW</span>
      </button>
      <div class="clock"><time id="now"></time> <small>UTC</small></div>
      <button id="layout" data-tip="Configure docked panels">
        <i data-i="layout"></i>
      </button>
      ${readOnly ? `` : `<div id="account" class="menu" hidden></div>`}<div id="panels" class="menu" hidden></div>
    </header>
    <main id="workspace">
      <aside id="fleet" class="panel">
        <div class="bar">
          <i data-i="fleet"></i>Fleet <em id="count">00</em>
          <div class="flex"></div>
          <small id="fleet-fresh" tabindex="0" data-tip="Latest delivered status acquired within 30 seconds of the displayed clock. This measures report age only. Individual stale and motion gates still apply."></small>
          <button data-hide="fleet" data-tip="Collapse fleet">
            <i data-i="left"></i>
          </button>
        </div>
        <div id="manifest"></div>
        ${
          readOnly
            ? `<div class="shelf" id="observations"></div>`
            : `<div class="shelf">
          <div class="bar">
            <i data-i="layers"></i>Objects <em id="objects-count"></em>
            <div class="flex"></div>
            <button id="add-object" data-tip="Choose a chart drawing tool">
              <i data-i="plus"></i>
            </button>
          </div>
          <div id="objects"></div>
        </div>`
        }
        <div
          id="fleet-grip"
          class="grip"
          role="separator"
          aria-label="Resize fleet"
          aria-orientation="vertical"
          tabindex="0"
          data-tip="Drag to resize. Arrow keys adjust panel width."
        ></div>
      </aside>
      <section id="chart" aria-label="Columbia River chart">
        <canvas
          tabindex="0"
          id="map"
          aria-label="Interactive chart. Arrows pan. Plus and minus zoom. Escape cancels a draft."
        ></canvas>
        <div id="clusters" aria-label="Grouped fixes"></div><div id="pick-boat" class="menu" hidden></div><div class="map-name">
          <span>Columbia River</span><span>Hood River · Lyle</span>
        </div>
        <button
          id="layers"
          aria-controls="layer-menu"
          aria-expanded="false"
          data-tip="Chart layers · Sailing, Weather and Planning"
        >
          <i data-i="layers"></i><span>Layers</span><i data-i="down"></i>
        </button>
        <section id="layer-menu" aria-label="Chart layers" hidden></section>
        <div id="wind-points"></div>
        <div id="legend" aria-label="Displayed vectors"></div>
        <div id="sources" aria-label="Wind sources"></div>
        ${
          readOnly
            ? ``
            : `<input
          type="file"
          id="measurements"
          aria-label="Choose local wind JSON"
          accept=".json,application/json"
          hidden
        />`
        }
        <div class="tools" id="drawbar" aria-label="Chart tools"></div>
        <div id="map-actions"></div>
        <div class="north" data-tip="True north · WGS84" tabindex="0">
          <b>N</b
          ><svg viewBox="0 0 36 44">
            <path d="M18 2 31 39 18 31 5 39Z" fill="#d9e8ec" />
            <path d="M18 2 18 31 31 39Z" fill="#598597" />
          </svg>
        </div>
        <div class="tools" id="zoom">
          <button data-map="in" data-tip="Zoom in (+)">
            <i data-i="plus"></i></button
          ><button data-map="out" data-tip="Zoom out (−)">
            <i data-i="minus"></i></button
          ><button data-map="all" data-tip="Hood River Bridge to Lyle Sandbar">
            <i data-i="expand"></i></button
          ><button data-map="reset" data-tip="Fit fleet">
            <i data-i="focus"></i>
          </button>
        </div>
        <div id="map-foot">
          <span id="pos"></span
          ><span
            id="credit"
            tabindex="0"
            data-tip="NOAA electronic chart extract and USGS 3DEP. Geographic display only. Refer to vessel route checks."
            >NOAA ENC · USGS 3DEP</span
          >
        </div>
      </section>
      <aside id="inspect" class="panel">
        <div id="inspect-content"></div>
        <div
          id="inspect-grip"
          class="grip"
          role="separator"
          aria-label="Resize inspector"
          aria-orientation="vertical"
          tabindex="0"
          data-tip="Drag to resize. Arrow keys adjust panel width."
        ></div>
      </aside>
      ${
        readOnly || !demo
          ? ``
          : `<aside id="simulation" class="panel" hidden>
        <div class="bar">
          <i data-i="cube"></i>Simulation <span class="sim-label">TRUTH</span>
          <div class="flex"></div>
          <button data-hide="sim" data-tip="Close simulator dock">
            <i data-i="close"></i>
          </button>
        </div>
        <div id="sim-status" class="bar" tabindex="0"
          data-tip="Solver elapsed time starts with seven seconds of sensor warm-up. Station UTC keeps running through setup, delayed reports and a paused boat."></div>
        <div id="preview" aria-label="Vessel truth scene"></div>
        <div id="sim-body"></div>
      </aside>`
      }
    </main>
    <footer id="bottom">
      <div class="time-controls">
        <button id="play" data-tip="Play or pause recorded reports">
          <i data-i="play"></i></button
        ><button id="speed" data-tip="Replay speed">1×</button
        ><time id="time"></time
        ><button id="latest" data-tip="Return to current reports">
          <i data-i="latest"></i>Now
        </button>
      </div>
      <div class="scale">
        <canvas id="ticks"></canvas
        ><input
          aria-label="Report playhead"
          id="cursor"
          type="range"
          min="0"
          max="1800"
          value="1800"
        />
      </div>
      <div id="ticker"></div>
    </footer>
    <div id="hint" role="tooltip" hidden></div>
    <div id="notice" role="status" hidden></div>
  `;
