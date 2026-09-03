/* Style builder for the "How to use" tab.
 *
 * The controls set the corrplot parameters, the preview draws them, and the
 * code block below shows the call that makes the same plot. The preview uses
 * the geometry of corrplotpy: the circle radius is 0.9 * sqrt(|r|) / 2, the
 * square side is sqrt(|r|), the ellipse has 99 points, the pie has the angle
 * 2 * pi * r, and each color is palette[floor((r + 1) / 2 * n)].
 *
 * The data comes from corrplotpy (compare/make_builder_data.py), so the
 * preview and the Python output agree.
 */
(function () {
  "use strict";

  var DATA = window.CORRPLOT_DEMO;
  if (!DATA) { return; }

  var CELL = 30;          // pixels for one cell
  var LABEL = 46;         // space for the text labels
  var LEGEND = 62;        // space for the color legend
  var PAD = 10;
  var N = DATA.names.length;

  var state = {
    cor_method: "pearson",
    method: "circle",
    lower: "number",
    type: "full",
    order: "original",
    diag: true,
    palette: "COL2:RdBu",
    reverse: false,
    outline: false,
    addCoef: false,
    tl_col: "red",
    tl_srt: 90,
    tl_srt_row: 0,
    tl_pos: "auto",
    title: "",
    coef_col: "black",
    cl_pos: "auto",
    addrect: 0,
    insig: "none",
    sig_level: 0.05,
    font: "default",
    tl_cex: 1,
    number_cex: 0.7,
    format: "png",
    dpi: 200,
    width: 7,
    height: 7,
    transparent: false,
    utc: false
  };

  function currentState() { return state; }

  var FONT_STACK = {
    "default": "'Nimbus Sans','Helvetica','Arial','Liberation Sans',sans-serif",
    "Helvetica": "'Nimbus Sans','Helvetica','Arial','Liberation Sans',sans-serif",
    "Arial": "'Arial','Liberation Sans','Arimo',sans-serif",
    "Calibri": "'Calibri','Carlito',sans-serif",
    "Times New Roman": "'Times New Roman','Liberation Serif','Tinos',serif"
  };

  /* ---------------------------------------------------------------- */
  /* drawing                                                           */
  /* ---------------------------------------------------------------- */
  /* the chosen palette, reversed when the reverse switch is on */
  function activePalette() {
    var pal = DATA.palettes[state.palette];
    return state.reverse ? pal.slice().reverse() : pal;
  }

  function colorFor(v) {
    var pal = activePalette();
    var t = (v + 1) / 2;
    if (t <= 0) { t = 0; }
    if (t >= 1) { t = 1 - 1e-16; }
    return pal[Math.floor(t * pal.length)];
  }

  /* The coefficient decides the matrix, the p-values, the sequences and the
     clusters, so every one of them comes from the same block of the data. */
  function block() {
    return DATA.methods[state.cor_method] || DATA.methods.pearson;
  }

  function ordered() {
    var b = block();
    var idx = b.orders[state.order];
    var m = [], p = [], names = [];
    for (var i = 0; i < N; i++) {
      names.push(DATA.names[idx[i]]);
      var rowM = [], rowP = [];
      for (var j = 0; j < N; j++) {
        rowM.push(b.corr[idx[i]][idx[j]]);
        rowP.push(b.p[idx[i]][idx[j]]);
      }
      m.push(rowM); p.push(rowP);
    }
    return { corr: m, p: p, names: names };
  }

  /* Corners of the outline of the cluster block p to q - 1, in cell
     units from the top left of the matrix; the same shape as
     corrplotpy.rect.cluster_outline. */
  function outlinePoints(p, q, which) {
    var type = which || state.type;
    if (type === "full") {
      return [[p, p], [q, p], [q, q], [p, q]];
    }
    var d = diagShown() ? 0 : 1;
    if (q - p <= d) { return []; }
    var pts = [];
    var t;
    if (type === "upper") {
      pts.push([p + d, p], [q, p], [q, q - d]);
      for (t = q; t > p + d; t--) { pts.push([t - 1, t - d], [t - 1, t - d - 1]); }
    } else {
      pts.push([p, p + d], [p, q], [q - d, q]);
      for (t = q; t > p + d; t--) { pts.push([t - d, t - 1], [t - d - 1, t - 1]); }
    }
    pts.pop();
    return pts;
  }

  /* corrplot.mixed draws the diagonal in neither triangle by default, and
     the preview follows that default */
  function diagShown() { return state.type === "mixed" ? false : state.diag; }

  /* the symbol of one cell: the lower symbol in the lower triangle of a
     mixed plot, the main symbol everywhere else */
  function cellMethod(i, j) {
    return state.type === "mixed" && i > j ? state.lower : state.method;
  }

  function visible(i, j) {
    if (!diagShown() && i === j) { return false; }
    if (state.type === "upper" && i > j) { return false; }
    if (state.type === "lower" && i < j) { return false; }
    return true;
  }

  function el(name, attrs, text) {
    var node = document.createElementNS("http://www.w3.org/2000/svg", name);
    for (var k in attrs) {
      if (Object.prototype.hasOwnProperty.call(attrs, k)) {
        node.setAttribute(k, attrs[k]);
      }
    }
    if (text !== undefined) { node.textContent = text; }
    return node;
  }

  function ellipsePoints(rho, cx, cy, r) {
    var pts = [], k, x, y, a = Math.acos(Math.max(-1, Math.min(1, rho)));
    for (var s = 0; s < 99; s++) {
      k = (2 * Math.PI * s) / 98;
      x = Math.cos(k + a / 2) / 2;
      y = Math.cos(k - a / 2) / 2;
      pts.push((cx + 0.85 * x * r).toFixed(2) + "," + (cy - 0.85 * y * r).toFixed(2));
    }
    return pts.join(" ");
  }

  function piePath(value, cx, cy, r) {
    var theta = value * 2 * Math.PI;
    var steps = Math.max(2, Math.ceil(Math.abs(theta) * 100 / (2 * Math.PI)));
    var d = ["M", cx, cy];
    for (var s = 0; s <= steps; s++) {
      var k = Math.PI / 2 - (theta * s) / steps;
      d.push("L", (cx + Math.cos(k) * r).toFixed(2), (cy - Math.sin(k) * r).toFixed(2));
    }
    d.push("Z");
    return d.join(" ");
  }

  /* corrplot's default legend position depends on the layout: right for a
     full or upper plot, below for a lower plot. The preview follows the
     same rule, so "auto" in the builder and no cl_pos in the code agree. */
  function legendPos(st) {
    st = st || state;
    if (st.cl_pos !== "auto") { return st.cl_pos; }
    return st.type === "lower" ? "b" : "r";
  }

  /* corrplot.mixed accepts only 'd', 'lt' and 'n' for the label place;
     another choice falls back to the default for a mixed plot */
  function tlPosSetting(st) {
    st = st || state;
    if (st.type === "mixed" && st.tl_pos !== "auto" &&
        ["d", "lt", "n"].indexOf(st.tl_pos) < 0) {
      return "auto";
    }
    return st.tl_pos;
  }

  function labelPos() {
    var pos = tlPosSetting();
    if (pos !== "auto") { return pos; }
    if (state.type === "mixed") { return "d"; }
    if (state.type === "upper") { return "td"; }
    if (state.type === "lower") { return "ld"; }
    return "lt";
  }

  /* The levels that insig='label_sig' marks with one, two and three stars:
     0.001, 0.01 and the chosen level, in the order corrplot takes them. */
  function starLevels(st) {
    st = st || state;
    return [0.001, 0.01, st.sig_level].filter(function (v, i, a) {
      return v <= st.sig_level && a.indexOf(v) === i;
    }).sort(function (a, b) { return a - b; });
  }

  /* a single-quoted string literal; the same escape works in Python and R */
  function pyString(text) {
    return "'" + String(text).replace(/\\/g, "\\\\").replace(/'/g, "\\'") + "'";
  }

  function draw() {
    var data = ordered();
    var svg = document.getElementById("cp-preview");
    while (svg.firstChild) { svg.removeChild(svg.firstChild); }

    var pos0 = labelPos();
    var left = PAD + (pos0.indexOf("l") >= 0 || pos0.indexOf("d") >= 0 ? LABEL : 8);
    var top = PAD + (pos0.indexOf("t") >= 0 || pos0.indexOf("d") >= 0 ? LABEL : 8);
    var titleBand = state.title ? 22 : 0;
    top += titleBand;
    var clpos = legendPos();
    var width = left + N * CELL + (clpos === "r" ? LEGEND : 0) + PAD;
    var height = top + N * CELL + (clpos === "b" ? 46 : 0) + PAD;
    svg.setAttribute("viewBox", "0 0 " + width + " " + height);
    svg.setAttribute("width", "100%");

    /* corrplot draws no grid for color and shade; corrplot.mixed always
       draws a grey grid */
    var gridCol = state.type !== "mixed" &&
      (state.method === "color" || state.method === "shade")
      ? "none" : "#BEBEBE";
    svg.setAttribute("font-family", FONT_STACK[state.font] || FONT_STACK["default"]);

    if (state.title) {
      svg.appendChild(el("text", {
        x: left + N * CELL / 2, y: PAD + 12, "text-anchor": "middle",
        "font-size": 14, "font-weight": "bold", fill: "#1e2420"
      }, state.title));
    }

    for (var i = 0; i < N; i++) {
      for (var j = 0; j < N; j++) {
        if (!visible(i, j)) { continue; }
        var v = data.corr[i][j];
        var p = data.p[i][j];
        var cx = left + j * CELL + CELL / 2;
        var cy = top + i * CELL + CELL / 2;
        var fill = colorFor(v);
        var stroke = state.outline ? "black" : fill;
        var method = cellMethod(i, j);

        if (state.insig === "blank" && p > state.sig_level) {
          svg.appendChild(el("rect", {
            x: cx - CELL / 2, y: cy - CELL / 2, width: CELL, height: CELL,
            fill: "white", stroke: gridCol
          }));
          continue;
        }

        if (method === "circle") {
          svg.appendChild(el("circle", {
            cx: cx, cy: cy, r: 0.9 * Math.sqrt(Math.abs(v)) / 2 * CELL,
            fill: fill, stroke: stroke
          }));
        } else if (method === "square") {
          var side = Math.sqrt(Math.abs(v)) * CELL;
          svg.appendChild(el("rect", {
            x: cx - side / 2, y: cy - side / 2, width: side, height: side,
            fill: fill, stroke: stroke
          }));
        } else if (method === "ellipse") {
          svg.appendChild(el("polygon", {
            points: ellipsePoints(v, cx, cy, CELL), fill: fill, stroke: stroke
          }));
        } else if (method === "color") {
          svg.appendChild(el("rect", {
            x: cx - CELL / 2, y: cy - CELL / 2, width: CELL, height: CELL,
            fill: fill, stroke: fill
          }));
        } else if (method === "shade") {
          svg.appendChild(el("rect", {
            x: cx - CELL / 2, y: cy - CELL / 2, width: CELL, height: CELL,
            fill: fill, stroke: fill
          }));
          if (v < 0) {
            var x1 = cx - CELL / 2, x2 = cx + CELL / 2;
            var y1 = cy - CELL / 2, y2 = cy + CELL / 2;
            [[x1, cy, cx, y2], [x1, y1, x2, y2], [cx, y1, x2, cy]].forEach(
              function (s) {
                svg.appendChild(el("line", {
                  x1: s[0], y1: s[1], x2: s[2], y2: s[3],
                  stroke: "white", "stroke-width": 1
                }));
              });
          }
        } else if (method === "pie") {
          svg.appendChild(el("circle", {
            cx: cx, cy: cy, r: 0.425 * CELL, fill: "white", stroke: stroke
          }));
          svg.appendChild(el("path", {
            d: piePath(v, cx, cy, 0.425 * CELL), fill: fill, stroke: "black",
            "stroke-width": 0.7
          }));
        } else if (method === "number") {
          svg.appendChild(el("text", {
            x: cx, y: cy + 3.5, "text-anchor": "middle",
            "font-size": 9.5 * state.number_cex / 0.7, "font-weight": "bold",
            fill: fill
          }, v.toFixed(2)));
        }

        if (gridCol !== "none") {
          svg.appendChild(el("rect", {
            x: cx - CELL / 2, y: cy - CELL / 2, width: CELL, height: CELL,
            fill: "none", stroke: gridCol
          }));
        }

        if (state.addCoef && method !== "number") {
          svg.appendChild(el("text", {
            x: cx, y: cy + 3.5, "text-anchor": "middle",
            "font-size": 8.5 * state.number_cex / 0.7, "font-weight": "bold",
            fill: numberColor(v, fill, method)
          }, v.toFixed(2)));
        }

        if (state.insig === "pch" && p > state.sig_level) {
          var d = CELL * 0.3;
          svg.appendChild(el("path", {
            d: "M" + (cx - d) + " " + (cy - d) + " L" + (cx + d) + " " + (cy + d) +
               " M" + (cx - d) + " " + (cy + d) + " L" + (cx + d) + " " + (cy - d),
            stroke: "black", "stroke-width": 1.4, fill: "none"
          }));
        }
        if (state.insig === "label_sig" && p < state.sig_level) {
          var levels = starLevels();
          var stars = "*".repeat(levels.length - levels.findIndex(function (lv) {
            return p < lv;
          }));
          /* corrplotpy moves the marks up when a number is printed and,
             with pch_col='auto', colors each mark by contrast */
          var numbered = state.addCoef || method === "number";
          svg.appendChild(el("text", {
            x: cx, y: numbered ? cy - 0.22 * CELL : cy + 4,
            "text-anchor": "middle", "font-size": 11, "font-weight": "bold",
            fill: numberColor(v, fill, method, true)
          }, stars));
        }
      }
    }

    /* labels, in the positions R uses for each layout.
       R sets tl.pos to "lt" for full, "ld" for lower and "td" for upper. The
       letter "d" moves one set of names onto the diagonal, because a label at
       the edge of an upper or lower plot points at an empty row. */
    var pos = labelPos();
    var colOnDiag = pos === "ld";
    var rowOnDiag = pos === "td" || pos === "d";
    var drawCols = pos !== "n" && pos !== "d";
    var drawRows = pos !== "n";

    for (var t = 0; t < N; t++) {
      var lx = left + t * CELL + CELL / 2;
      var ly = top + t * CELL + CELL / 2;
      var anchor = state.tl_srt === 0 ? "middle" : "start";

      if (drawCols) {
        var ty = colOnDiag ? top + t * CELL - 6 : top - 6;
        svg.appendChild(el("text", {
          x: lx, y: ty, fill: state.tl_col, "font-size": 11 * state.tl_cex,
          "text-anchor": anchor,
          transform: state.tl_srt === 0 ? "" :
            "rotate(-" + state.tl_srt + " " + lx + " " + ty + ")"
        }, data.names[t]));
      }

      if (drawRows) {
        /* "td" puts the name to the left of the diagonal cell; "d" centers
           the name in the diagonal cell, as R does */
        var inCell = pos === "d";
        var rx = inCell ? lx : (rowOnDiag ? left + t * CELL - 4 : left - 6);
        var ry = ly + (state.tl_srt_row === 0 ? 4 : 3);
        svg.appendChild(el("text", {
          x: rx, y: ry, fill: state.tl_col,
          "font-size": 11 * state.tl_cex,
          "text-anchor": inCell ? "middle" : "end",
          transform: state.tl_srt_row === 0 ? "" :
            "rotate(-" + state.tl_srt_row + " " + rx + " " + ry + ")"
        }, data.names[t]));
      }
    }

    /* cluster outlines: the rectangle for type full, as in R; for upper
       and lower the outline of the shown cells, as corrplotpy draws it */
    if (state.addrect > 1 && state.order === "hclust") {
      var sizes = block().rects[String(state.addrect)];
      var start = 0;
      /* a mixed plot shows the whole matrix, so the block is a rectangle */
      var shapes = [state.type === "mixed" ? "full" : state.type];
      for (var c = 0; c < sizes.length; c++) {
        shapes.forEach(function (shape) {
          var pts = outlinePoints(start, start + sizes[c], shape);
          if (pts.length) {
            svg.appendChild(el("polygon", {
              points: pts.map(function (pt) {
                return (left + pt[0] * CELL) + "," + (top + pt[1] * CELL);
              }).join(" "),
              fill: "none", stroke: "black", "stroke-width": 1.6
            }));
          }
        });
        start += sizes[c];
      }
    }

    /* color legend */
    if (legendPos() !== "n") {
      var pal = activePalette();
      var vertical = legendPos() === "r";
      var barLen = vertical ? N * CELL : N * CELL;
      var bx = vertical ? left + N * CELL + 12 : left;
      var by = vertical ? top : top + N * CELL + 14;
      var thick = 12;
      for (var s2 = 0; s2 < pal.length; s2++) {
        var frac = s2 / pal.length;
        if (vertical) {
          svg.appendChild(el("rect", {
            x: bx, y: by + barLen - (frac + 1 / pal.length) * barLen,
            width: thick, height: barLen / pal.length + 0.6, fill: pal[s2]
          }));
        } else {
          svg.appendChild(el("rect", {
            x: bx + frac * barLen, y: by,
            width: barLen / pal.length + 0.6, height: thick, fill: pal[s2]
          }));
        }
      }
      svg.appendChild(el("rect", {
        x: bx, y: by, width: vertical ? thick : barLen,
        height: vertical ? barLen : thick, fill: "none", stroke: "black"
      }));
      var ticks = [-1, -0.5, 0, 0.5, 1];
      for (var q = 0; q < ticks.length; q++) {
        var f = (ticks[q] + 1) / 2;
        if (vertical) {
          svg.appendChild(el("text", {
            x: bx + thick + 4, y: by + barLen - f * barLen + 3.5,
            "font-size": 9, fill: "#333"
          }, String(ticks[q])));
        } else {
          svg.appendChild(el("text", {
            x: bx + f * barLen, y: by + thick + 11, "font-size": 9,
            "text-anchor": "middle", fill: "#333"
          }, String(ticks[q])));
        }
      }
    }
  }

  /* ---------------------------------------------------------------- */
  /* code                                                              */
  /* ---------------------------------------------------------------- */
  function pythonCode(st) {
    var state = st || currentState();
    var mixed = state.type === "mixed";
    var imports = [mixed ? "corrplot_mixed" : "corrplot"];
    if (state.insig !== "none") { imports.push("cor_mtest"); }
    if ((state.palette !== "COL2:RdBu" || state.reverse) &&
        state.palette.indexOf("mpl:") !== 0) {
      imports.push(state.palette.split(":")[0]);
    }
    var head = [
      "import pandas as pd",
      "from corrplotpy import " + imports.join(", "),
      "",
      "# variables in columns",
      "df = pd.read_csv('my_data.csv')",
      state.cor_method === "pearson"
        ? "M = df.corr()"
        : "M = df.corr(method='" + state.cor_method + "')"
    ];
    var args = ["M"];
    if (mixed) {
      args.push("lower='" + state.lower + "'", "upper='" + state.method + "'");
    } else if (state.method !== "circle") {
      args.push("method='" + state.method + "'");
    }
    if (!mixed && state.type !== "full") { args.push("type='" + state.type + "'"); }
    if (state.order !== "original") { args.push("order='" + state.order + "'"); }
    if (!mixed && !state.diag) { args.push("diag=False"); }
    if (state.addrect > 1 && state.order === "hclust") {
      args.push("addrect=" + state.addrect);
    }
    if (state.palette.indexOf("mpl:") === 0) {
      /* matplotlib registers the reversed colormap under the _r suffix */
      args.push("col='" + state.palette.split(":")[1] +
                (state.reverse ? "_r" : "") + "'");
    } else if (state.palette !== "COL2:RdBu" || state.reverse) {
      var parts = state.palette.split(":");
      args.push("col=" + parts[0] + "('" + parts[1] + "', 200)" +
                (state.reverse ? "[::-1]" : ""));
    }
    if (state.outline) { args.push("outline=True"); }
    if (state.addCoef) {
      args.push("addCoef_col='" + state.coef_col + "'",
                "number_cex=" + state.number_cex);
    }
    if (state.font !== "default") { args.push("font_family='" + state.font + "'"); }
    if (state.tl_cex !== 1) { args.push("tl_cex=" + state.tl_cex); }
    if (state.tl_col !== "red") { args.push("tl_col='" + state.tl_col + "'"); }
    if (state.tl_srt !== 90) { args.push("tl_srt=" + state.tl_srt); }
    if (state.tl_srt_row !== 0) {
      args.push("tl_srt_row=" + state.tl_srt_row);
    }
    if (state.cl_pos !== "auto") { args.push("cl_pos='" + state.cl_pos + "'"); }
    if (tlPosSetting(state) !== "auto") {
      args.push("tl_pos='" + state.tl_pos + "'");
    }
    if (state.title) {
      args.push("title=" + pyString(state.title), "mar=(0, 0, 1, 0)");
    }
    if (state.insig !== "none") {
      head.push(state.cor_method === "pearson"
        ? "tests = cor_mtest(df, conf_level=0.95)"
        : "tests = cor_mtest(df, method='" + state.cor_method +
          "', conf_level=0.95)");
      args.push("p_mat=tests['p']",
                state.insig === "label_sig"
                  ? "sig_level=[" + starLevels(state).join(", ") + "]"
                  : "sig_level=" + state.sig_level,
                "insig='" + state.insig + "'");
      if (state.insig === "label_sig") {
        args.push("pch_cex=0.9", "pch_col='auto'");
      }
    }
    head.push("");
    var save = ["'corrplot." + state.format + "'"];
    if (state.dpi !== 200) { save.push("dpi=" + state.dpi); }
    if (state.width !== 7 || state.height !== 7) {
      save.push("size=(" + state.width + ", " + state.height + ")");
    }
    if (state.transparent) { save.push("transparent=True"); }
    if (state.utc) { save.push("utc_name=True"); }
    return head.join("\n") +
      wrap(mixed ? "res = corrplot_mixed(" : "res = corrplot(", args) + "\n" +
      wrap("res.save(", save);
  }

  function rCode(st) {
    var state = st || currentState();
    var head = ["library(corrplot)", "",
                "# variables in columns",
                "df <- read.csv('my_data.csv')",
                state.cor_method === "pearson"
                  ? "M <- cor(df)"
                  : "M <- cor(df, method = '" + state.cor_method + "')"];
    var mixed = state.type === "mixed";
    var args = ["M"];
    if (mixed) {
      args.push("lower = '" + state.lower + "'", "upper = '" + state.method + "'");
    } else if (state.method !== "circle") {
      args.push("method = '" + state.method + "'");
    }
    if (!mixed && state.type !== "full") { args.push("type = '" + state.type + "'"); }
    if (state.order !== "original") { args.push("order = '" + state.order + "'"); }
    if (!mixed && !state.diag) { args.push("diag = FALSE"); }
    if (state.addrect > 1 && state.order === "hclust") {
      if (state.type === "mixed") {
        head.push("# R draws no cluster rectangles in corrplot.mixed().",
                  "# corrplotpy outlines each cluster once, over both",
                  "# triangles.");
      } else if (state.type !== "full") {
        head.push("# R draws the cluster rectangles only for type = 'full'.",
                  "# corrplotpy outlines the shown cells of each cluster",
                  "# for 'upper' and 'lower' as well.");
      }
      args.push("addrect = " + state.addrect);
    }
    if (state.palette.indexOf("mpl:") === 0) {
      head.splice(1, 0, "library(viridisLite)");
      args.push("col = " + state.palette.split(":")[1] + "(200" +
                (state.reverse ? ", direction = -1" : "") + ")");
    } else if (state.palette !== "COL2:RdBu" || state.reverse) {
      var parts = state.palette.split(":");
      var call = parts[0] + "('" + parts[1] + "', 200)";
      args.push("col = " + (state.reverse ? "rev(" + call + ")" : call));
    }
    if (state.outline) { args.push("outline = TRUE"); }
    if (state.addCoef) {
      if (state.coef_col === "auto") {
        head.push("# R takes one color for every number and has no 'auto'.",
                  "# corrplotpy adds addCoef_col='auto', which gives each",
                  "# number black or white for the color under it.");
      }
      args.push("addCoef.col = '" +
                (state.coef_col === "auto" ? "black" : state.coef_col) + "'",
                "number.cex = " + state.number_cex);
    }
    if (state.tl_cex !== 1) { args.push("tl.cex = " + state.tl_cex); }
    if (state.tl_col !== "red") { args.push("tl.col = '" + state.tl_col + "'"); }
    if (state.tl_srt !== 90) { args.push("tl.srt = " + state.tl_srt); }
    if (state.tl_srt_row !== 0) {
      head.push("# R draws the row names horizontal and has no argument for",
                "# their angle. corrplotpy adds tl_srt_row for that.");
    }
    if (state.cl_pos !== "auto") { args.push("cl.pos = '" + state.cl_pos + "'"); }
    if (tlPosSetting(state) !== "auto") {
      args.push("tl.pos = '" + state.tl_pos + "'");
    }
    if (state.title) {
      args.push("title = " + pyString(state.title), "mar = c(0, 0, 1, 0)");
    }
    if (state.insig !== "none") {
      head.push(state.cor_method === "pearson"
        ? "testRes <- cor.mtest(df, conf.level = 0.95)"
        : "testRes <- cor.mtest(df, method = '" + state.cor_method +
          "', conf.level = 0.95)");
      args.push("p.mat = testRes$p",
                state.insig === "label_sig"
                  ? "sig.level = c(" + starLevels(state).join(", ") + ")"
                  : "sig.level = " + state.sig_level,
                "insig = '" + state.insig + "'");
      if (state.insig === "label_sig") {
        args.push("pch.cex = 0.9");
        head.push("# R draws the marks in one color at the cell center.",
                  "# corrplotpy adds pch_col='auto', black or white by",
                  "# contrast, and moves the marks above a printed number.");
      }
    }
    head.push("");
    var fname = state.utc
      ? "paste0('corrplot_', format(Sys.time(), '%Y%m%dT%H%M%SZ', tz = 'UTC'), '." +
        state.format + "')"
      : "'corrplot." + state.format + "'";
    var device = state.format === "png"
      ? ("png(" + fname + ", width = " + state.width + ", height = " +
         state.height + ", units = 'in', res = " + state.dpi +
         (state.transparent ? ", bg = 'transparent'" : "") + ")")
      : (state.format + "(" + fname + ", width = " +
         state.width + ", height = " + state.height + ")");
    var fontLine = state.font === "default" ? "" :
      "par(family = '" + state.font + "')\n";
    return head.join("\n") + device + "\n" + fontLine +
      wrap(mixed ? "corrplot.mixed(" : "corrplot(", args) + "\ndev.off()";
  }

  function wrap(prefix, args) {
    var lines = [], current = prefix;
    var indent = new Array(prefix.length + 1).join(" ");
    for (var i = 0; i < args.length; i++) {
      var piece = args[i] + (i === args.length - 1 ? ")" : ", ");
      if (current.length + piece.length > 42) {
        lines.push(current.replace(/\s+$/, ""));
        current = indent;
      }
      current += piece;
    }
    lines.push(current.replace(/\s+$/, ""));
    return lines.join("\n");
  }

  function utcStamp() {
    return new Date().toISOString().replace(/[-:]/g, "").split(".")[0] + "Z";
  }

  function svgText() {
    var svg = document.getElementById("cp-preview").cloneNode(true);
    svg.setAttribute("xmlns", "http://www.w3.org/2000/svg");
    var white = document.createElementNS("http://www.w3.org/2000/svg", "rect");
    white.setAttribute("width", "100%");
    white.setAttribute("height", "100%");
    white.setAttribute("fill", state.transparent ? "none" : "white");
    svg.insertBefore(white, svg.firstChild);
    return new XMLSerializer().serializeToString(svg);
  }

  function render() {
    draw();
    var lang = document.querySelector("input[name=cp-lang]:checked").value;
    document.getElementById("cp-code").textContent =
      lang === "r" ? rCode() : pythonCode();
    var mixed = state.type === "mixed";
    document.getElementById("cp-lower-picker").parentNode.hidden = !mixed;
    document.getElementById("cp-method-picker").parentNode
      .querySelector("span").textContent =
      mixed ? "UPPER SYMBOL (upper)" : "SYMBOL (method)";
    document.getElementById("cp-diag").disabled = mixed;
    var rectRow = document.getElementById("cp-rect-row");
    rectRow.style.opacity = state.order === "hclust" ? "1" : "0.45";
    document.getElementById("cp-addrect").disabled = state.order !== "hclust";
    var sigRow = document.getElementById("cp-sig-row");
    sigRow.style.opacity = state.insig === "none" ? "0.45" : "1";
    document.getElementById("cp-siglevel").disabled = state.insig === "none";
  }

  /* ---------------------------------------------------------------- */
  /* pickers: a small drawing of each choice instead of a word          */
  /* ---------------------------------------------------------------- */
  var METHOD_ICONS = {
    circle: '<circle cx="13" cy="13" r="9" fill="#2166AC"/>',
    square: '<rect x="4.5" y="4.5" width="17" height="17" fill="#2166AC"/>',
    ellipse: '<ellipse cx="13" cy="13" rx="10" ry="4.5" fill="#2166AC" ' +
             'transform="rotate(-35 13 13)"/>',
    number: '<text x="13" y="17" text-anchor="middle" font-size="10" ' +
            'font-weight="bold" fill="#2166AC">.85</text>',
    shade: '<rect x="3" y="3" width="20" height="20" fill="#B2182B"/>' +
           '<path d="M3 13 L13 23 M3 3 L23 23 M13 3 L23 13" stroke="#fff" ' +
           'stroke-width="1.4"/>',
    color: '<rect x="3" y="3" width="20" height="20" fill="#2166AC"/>',
    pie: '<circle cx="13" cy="13" r="9.5" fill="#fff" stroke="#2166AC"/>' +
         '<path d="M13 13 L13 3.5 A9.5 9.5 0 0 1 21.5 16 Z" fill="#2166AC"/>'
  };

  var METHOD_NAMES = ["color", "circle", "square", "ellipse", "number",
                      "shade", "pie"];

  /* Two rows of ten. The first row is the six diverging ColorBrewer
     palettes of COL2 and four perceptually uniform matplotlib colormaps;
     the second row is the ten sequential ColorBrewer palettes of COL1.
     Every ColorBrewer palette that corrplot ships has the "colorblind
     safe" flag in colorbrewer_schemes.js, and cividis was designed for
     color vision deficiency. */
  var PALETTE_NAMES = ["COL2:RdBu", "COL2:BrBG", "COL2:PiYG", "COL2:PRGn",
                       "COL2:PuOr", "COL2:RdYlBu", "mpl:viridis",
                       "mpl:cividis", "mpl:plasma", "mpl:magma",
                       "COL1:Blues", "COL1:Greens", "COL1:YlGn",
                       "COL1:YlOrBr", "COL1:YlOrRd", "COL1:OrRd",
                       "COL1:Oranges", "COL1:Reds", "COL1:Purples",
                       "COL1:Greys"];
  function paletteTitle(name) {
    var parts = name.split(":");
    if (parts[0] === "mpl") {
      return parts[1] + ", a perceptually uniform matplotlib colormap" +
        (parts[1] === "cividis" ? " designed for color vision deficiency" : "") +
        "; col='" + parts[1] + "'";
    }
    return parts[1] + ", ColorBrewer, flagged colorblind safe; " +
      parts[0] + "('" + parts[1] + "')";
  }

  var COEF_COLORS = ["auto", "black", "white", "grey20", "grey50", "navy",
                     "red"];
  var CSS_COLOR = { grey20: "#333333", grey50: "#7F7F7F", navy: "#000080" };
  var COEF_TITLE = {
    auto: "auto: black or white, whichever has the higher contrast with " +
          "the color under the number"
  };

  /* WCAG 2.1 relative luminance and contrast ratio, the same rule that
     addCoef_col='auto' uses in the package. */
  function luminance(hex) {
    var v = hex.replace("#", "");
    if (v.length === 3) { v = v[0] + v[0] + v[1] + v[1] + v[2] + v[2]; }
    var parts = [0, 2, 4].map(function (i) {
      var c = parseInt(v.substr(i, 2), 16) / 255;
      return c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
    });
    return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2];
  }

  function ratio(a, b) {
    var high = Math.max(a, b), low = Math.min(a, b);
    return (high + 0.05) / (low + 0.05);
  }

  /* Width of the symbol in cell units, as the package computes it. */
  function symbolWidth(value, method) {
    var a = Math.abs(value);
    if (method === "circle") { return 0.9 * Math.sqrt(a); }
    if (method === "square") { return Math.sqrt(a); }
    if (method === "ellipse" || method === "pie") { return 0.85; }
    return 1;
  }

  function numberColor(value, fill, method, mark) {
    if (!mark && state.coef_col !== "auto") {
      return CSS_COLOR[state.coef_col] || state.coef_col;
    }
    /* four characters at about 0.55 em, against the symbol width */
    var textWidth = 4 * 0.55 * 9 * state.number_cex / CELL;
    var under = symbolWidth(value, method) >= textWidth ? fill : "#ffffff";
    var lum = luminance(under);
    return ratio(lum, 0) > ratio(lum, 1) ? "#000000" : "#ffffff";
  }

  function paletteBar(name, width, height) {
    var pal = DATA.palettes[name];
    var step = width / 12;
    var bars = "";
    for (var i = 0; i < 12; i++) {
      var c = pal[Math.floor(i / 12 * pal.length)];
      bars += '<rect x="' + (i * step).toFixed(1) + '" y="0" width="' +
        (step + 0.6).toFixed(1) + '" height="' + height + '" fill="' + c + '"/>';
    }
    return '<svg width="' + width + '" height="' + height + '" ' +
      'viewBox="0 0 ' + width + ' ' + height + '">' + bars + "</svg>";
  }

  function buildPickers() {
    var m = document.getElementById("cp-method-picker");
    m.innerHTML = METHOD_NAMES.map(function (name) {
      return '<button type="button" class="chip" data-value="' + name +
        '" title="' + name + '"><svg width="26" height="26" viewBox="0 0 26 26">' +
        METHOD_ICONS[name] + "</svg></button>";
    }).join("");

    var lower = document.getElementById("cp-lower-picker");
    lower.innerHTML = m.innerHTML;

    var p = document.getElementById("cp-palette-picker");
    p.innerHTML = PALETTE_NAMES.map(function (name) {
      return '<button type="button" class="chip wide" data-value="' + name +
        '" title="' + paletteTitle(name) + '">' +
        paletteBar(name, 46, 16) + "</button>";
    }).join("");

    var c = document.getElementById("cp-coefcol-picker");
    c.innerHTML = COEF_COLORS.map(function (name) {
      var face = name === "auto"
        ? '<path d="M10 3 A7 7 0 0 1 10 17 Z" fill="#111"/>' +
          '<path d="M10 3 A7 7 0 0 0 10 17 Z" fill="#fff"/>' +
          '<circle cx="10" cy="10" r="7" fill="none" stroke="#8a949a"/>'
        : '<circle cx="10" cy="10" r="7" fill="' + (CSS_COLOR[name] || name) +
          '" stroke="#8a949a"/>';
      return '<button type="button" class="chip" data-value="' + name +
        '" title="' + (COEF_TITLE[name] || name) +
        '"><svg width="20" height="20" viewBox="0 0 20 20">' + face +
        "</svg></button>";
    }).join("");

    bindPicker("cp-method-picker", "method");
    bindPicker("cp-lower-picker", "lower");
    bindPicker("cp-palette-picker", "palette");
    bindPicker("cp-coefcol-picker", "coef_col");
    markPickers();
  }

  function bindPicker(id, key) {
    document.getElementById(id).addEventListener("click", function (event) {
      var button = event.target.closest("button");
      if (!button) { return; }
      state[key] = button.getAttribute("data-value");
      if (key === "coef_col") {
        document.getElementById("cp-coef").checked = true;
        state.addCoef = true;
      }
      markPickers();
      render();
    });
  }

  function markPickers() {
    [["cp-method-picker", state.method], ["cp-lower-picker", state.lower],
     ["cp-palette-picker", state.palette],
     ["cp-coefcol-picker", state.coef_col]].forEach(function (pair) {
      var nodes = document.getElementById(pair[0]).querySelectorAll("button");
      Array.prototype.forEach.call(nodes, function (b) {
        b.setAttribute("aria-pressed",
                       b.getAttribute("data-value") === pair[1]);
      });
    });
  }

  /* ---------------------------------------------------------------- */
  /* controls                                                          */
  /* ---------------------------------------------------------------- */
  function bind() {
    var map = {
      "cp-type": "type", "cp-order": "order",
      "cp-tlcol": "tl_col", "cp-tlsrt": "tl_srt", "cp-tlpos": "tl_pos",
      "cp-tlsrtrow": "tl_srt_row", "cp-cormethod": "cor_method",
      "cp-clpos": "cl_pos", "cp-addrect": "addrect", "cp-insig": "insig",
      "cp-siglevel": "sig_level", "cp-font": "font", "cp-tlcex": "tl_cex",
      "cp-numcex": "number_cex", "cp-format": "format", "cp-dpi": "dpi",
      "cp-width": "width", "cp-height": "height", "cp-title": "title"
    };
    Object.keys(map).forEach(function (id) {
      var node = document.getElementById(id);
      node.addEventListener(id === "cp-title" ? "input" : "change", function () {
        var value = node.value;
        if (id === "cp-title") { value = value.trim(); }
        if (id === "cp-tlsrt" || id === "cp-tlsrtrow" ||
            id === "cp-addrect" || id === "cp-dpi") {
          value = parseInt(value, 10);
        }
        if (id === "cp-siglevel" || id === "cp-tlcex" || id === "cp-numcex" ||
            id === "cp-width" || id === "cp-height") {
          value = parseFloat(value);
        }
        state[map[id]] = value;
        render();
      });
    });
    ["cp-diag", "cp-outline", "cp-coef", "cp-transparent",
     "cp-utc", "cp-reverse"].forEach(function (id) {
      var node = document.getElementById(id);
      node.addEventListener("change", function () {
        state[{ "cp-diag": "diag", "cp-outline": "outline",
                "cp-coef": "addCoef", "cp-transparent": "transparent",
                "cp-utc": "utc", "cp-reverse": "reverse" }[id]] = node.checked;
        render();
      });
    });

    /* Copy to the clipboard, and say what happened in the status line.
       Without the clipboard API (an older browser, or an insecure page), the
       text goes into a selected textarea, so a manual copy still works. */
    function copyText(text, what) {
      var status = document.getElementById("cp-status");
      function ok() { status.textContent = what + " copied to the clipboard"; }
      function fallback() {
        var ta = document.createElement("textarea");
        ta.value = text;
        ta.setAttribute("aria-label", what);
        document.body.appendChild(ta);
        ta.select();
        var done = false;
        try { done = document.execCommand("copy"); } catch (e) { done = false; }
        document.body.removeChild(ta);
        status.textContent = done ? what + " copied to the clipboard"
          : "The browser did not allow the copy. Select the text and copy it.";
      }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(ok, fallback);
      } else {
        fallback();
      }
      setTimeout(function () { status.textContent = ""; }, 3000);
    }

    document.getElementById("cp-copysvg").addEventListener("click", function () {
      copyText(svgText(), "The SVG");
    });

    document.getElementById("cp-download").addEventListener("click", function () {
      var blob = new Blob([svgText()], { type: "image/svg+xml" });
      var a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = "corrplot_example_" + utcStamp() + ".svg";
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(a.href);
    });
    Array.prototype.forEach.call(
      document.querySelectorAll("input[name=cp-lang]"),
      function (node) { node.addEventListener("change", render); });

    document.getElementById("cp-copy").addEventListener("click", function () {
      copyText(document.getElementById("cp-code").textContent, "The code");
    });

    document.getElementById("cp-reset").addEventListener("click", function () {
      state = { method: "circle", lower: "number", type: "full",
                order: "original", diag: true,
                palette: "COL2:RdBu", reverse: false, outline: false,
                addCoef: false,
                tl_col: "red", tl_srt: 90, cl_pos: "auto", addrect: 0,
                insig: "none", sig_level: 0.05, tl_pos: "auto",
                tl_srt_row: 0, title: "", cor_method: "pearson",
                coef_col: "black", font: "default", tl_cex: 1,
                number_cex: 0.7, format: "png", dpi: 200, width: 7,
                height: 7, transparent: false, utc: false };
      document.getElementById("cp-cormethod").value = "pearson";
      document.getElementById("cp-type").value = "full";
      document.getElementById("cp-order").value = "original";
      document.getElementById("cp-tlpos").value = "auto";
      document.getElementById("cp-tlcol").value = "red";
      document.getElementById("cp-tlsrt").value = "90";
      document.getElementById("cp-tlsrtrow").value = "0";
      document.getElementById("cp-title").value = "";
      document.getElementById("cp-clpos").value = "auto";
      document.getElementById("cp-addrect").value = "0";
      document.getElementById("cp-insig").value = "none";
      document.getElementById("cp-siglevel").value = "0.05";
      document.getElementById("cp-diag").checked = true;
      document.getElementById("cp-outline").checked = false;
      document.getElementById("cp-reverse").checked = false;
      document.getElementById("cp-coef").checked = false;
      document.getElementById("cp-font").value = "default";
      document.getElementById("cp-tlcex").value = "1";
      document.getElementById("cp-numcex").value = "0.7";
      document.getElementById("cp-format").value = "png";
      document.getElementById("cp-dpi").value = "200";
      document.getElementById("cp-width").value = "7";
      document.getElementById("cp-height").value = "7";
      document.getElementById("cp-transparent").checked = false;
      document.getElementById("cp-utc").checked = false;
      markPickers();
      render();
    });
  }

  /* Under node (the builder test), export the generators and stop here. */
  if (typeof module !== "undefined" && module.exports) {
    module.exports = { pythonCode: pythonCode, rCode: rCode,
                       legendPos: legendPos, defaults: currentState() };
    return;
  }

  document.addEventListener("DOMContentLoaded", function () {
    if (!document.getElementById("cp-preview")) { return; }
    /* A click on the (i) must not open or close the group. */
    Array.prototype.forEach.call(
      document.querySelectorAll(".builder .info"),
      function (node) {
        node.addEventListener("click", function (event) {
          event.preventDefault();
          event.stopPropagation();
        });
      });
    buildPickers();
    bind();
    render();
  });
}());
