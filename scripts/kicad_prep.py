#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Unified KiCad 9 (pcbnew + kicad-cli) Board Preparation, SES/Route Import, and DRC Evaluator.

Runs under KiCad's Python environment (tested with KiCad 9.0.1 on Linux and Windows):
  - prep:   Strips existing copper tracks/vias/zones, filters power/GND & single-pad nets
            uniformly, sanitizes duplicate footprint refs, saves:
              * <tag>.unrouted.kicad_pcb
              * <tag>.dsn                 (for Freerouting / ELECTRA / JLC EDA)
              * <tag>.kicad5.kicad_pcb    (for OpenROAD PcbRouter)
              * <tag>.board_spec.json     (exact pcbnew geometry for CoRoNet-V1)
              * <tag>.baseline.drc.json   (unrouted baseline KiCad DRC)
  - import-ses:   Imports Specctra .ses onto <tag>.unrouted.kicad_pcb, saves routed board, runs KiCad DRC.
  - import-json:  Writes CoRoNet-V1 segments/vias JSON onto <tag>.unrouted.kicad_pcb, saves routed board, runs KiCad DRC.
  - merge-tracks: Copies tracks/vias from PcbRouter .kicad_pcb onto <tag>.unrouted.kicad_pcb, runs KiCad DRC.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import sys

if sys.platform == "win32":
    try:
        import wx
        _WX_APP = wx.App(False)
    except Exception:
        _WX_APP = None
else:
    _WX_APP = None

import pcbnew

PWR_RE = re.compile(
    r"^(?:[/_+\-~!]*)(?:"
    r"[ADPM]?GND\w*|VSS\w*|EARTH|PE|CHASSIS|AGND\w*|DGND\w*|PGND\w*|GND_?\w*|"
    r"V(?:CC|DD|SS|EE|BUS|IN|OUT|BAT|SYS|REG|REF|USB|EXT|PP|CORE|IO|ANA|DIG|AUX|MCU|PWR|3V3|5V|12V|24V)\w*|"
    r"\+?\d+(?:\.\d+)?V\d*\w*|-\d+(?:\.\d+)?V\d*\w*|"
    r"3V3\w*|5V\w*|12V\w*|24V\w*|1V8\w*|2V5\w*|PWR\w*|POWER\w*"
    r")$",
    re.I,
)

# Routing-related copper DRC violation categories (excluding static silkscreen/library/courtyard warnings)
ROUTING_DRC_TYPES = {
    "shorting_items",
    "clearance",
    "track_dangling",
    "via_dangling",
    "copper_edge_clearance",
    "hole_clearance",
    "holes_co_located",
    "track_width",
    "via_diameter",
    "annular_width",
    "copper_sliver",
    "starved_thermal",
    "microvia_drill_out_of_range",
    "drill_out_of_range",
    "tracks_crossing",
    "via_hole_larger_than_pad",
    "padstack",
}


def is_power_or_ground(net_name: str) -> bool:
    clean = net_name.strip().strip('"')
    if not clean:
        return True
    base = clean.split("/")[-1]
    if base.lower().startswith("unconnected-"):
        return True
    if PWR_RE.match(clean) or PWR_RE.match(base):
        return True
    u = base.upper()
    if any(tok in u for tok in (
        "GND", "VCC", "VDD", "VBUS", "VSS", "POWER",
        "+3V3", "+5V", "+12V", "-12V", "+3.3V", "+1V8", "+2V5", "+1V2",
        "3V3_", "5V_", "12V_",
    )):
        return True
    return False


def nm2mm(val: float) -> float:
    return float(val) / 1e6


def run_kicad_drc(pcb_path: str, drc_json_path: str, kicad_cli: str = "kicad-cli") -> dict:
    cmd = [
        kicad_cli, "pcb", "drc",
        "--format", "json",
        "--severity-all",
        "--units", "mm",
        "-o", drc_json_path,
        pcb_path,
    ]
    p = subprocess.run(cmd, capture_output=True)
    if not os.path.isfile(drc_json_path):
        return {"rc": p.returncode, "error": "drc json not created"}
    with open(drc_json_path, "r", encoding="utf-8", errors="replace") as f:
        dj = json.load(f)
    vtypes = {}
    routing_vtypes = {}
    for v in dj.get("violations", []):
        vt = v.get("type", "unknown")
        vtypes[vt] = vtypes.get(vt, 0) + 1
        if vt in ROUTING_DRC_TYPES:
            routing_vtypes[vt] = routing_vtypes.get(vt, 0) + 1
    return {
        "rc": p.returncode,
        "unconnected_items": len(dj.get("unconnected_items", [])),
        "total_violations": len(dj.get("violations", [])),
        "routing_copper_violations": sum(routing_vtypes.values()),
        "routing_violation_types": routing_vtypes,
        "all_violation_types": vtypes,
    }


def measure_board_tracks(board: pcbnew.BOARD) -> dict:
    wl_mm = 0.0
    n_segs = 0
    n_vias = 0
    layers_used = set()
    for t in board.GetTracks():
        if t.Type() == pcbnew.PCB_TRACE_T:
            s, e = t.GetStart(), t.GetEnd()
            wl_mm += math.hypot(e.x - s.x, e.y - s.y) / 1e6
            n_segs += 1
            layers_used.add(board.GetLayerName(t.GetLayer()))
        elif t.Type() == pcbnew.PCB_VIA_T:
            n_vias += 1
    return {
        "wirelength_mm": round(wl_mm, 3),
        "wirelength_mil": round(wl_mm / 0.0254, 2),
        "segments": n_segs,
        "vias": n_vias,
        "layers_used": sorted(layers_used),
    }


def export_kicad5_minimal(board: pcbnew.BOARD, dst_pcb: str) -> None:
    """Export clean KiCad 4..9 board into KiCad 5.1.2 S-expr compatible with OpenROAD PcbRouter."""
    cu_ids = list(board.GetEnabledLayers().CuStack())
    cu_names = [board.GetLayerName(lid) for lid in cu_ids]
    top_name = cu_names[0] if cu_names else "F.Cu"
    bot_name = cu_names[-1] if cu_names else "B.Cu"

    # Map KiCad 8/9 copper layer IDs to KiCad 5 canonical IDs (0=top, 1..N=inner, 31=bottom)
    k5_lids = []
    for idx, lname in enumerate(cu_names):
        if idx == 0:
            k5_lids.append((0, lname))
        elif idx == len(cu_names) - 1:
            k5_lids.append((31, lname))
        else:
            k5_lids.append((idx, lname))

    lines = [
        "(kicad_pcb (version 20171130) (host pcbnew 5.1.2)",
        "  (general (thickness 1.6))",
        "  (page A4)",
        "  (layers",
    ]
    for lid, lname in k5_lids:
        lines.append(f"    ({lid} {lname} signal)")
    lines.append("    (44 Edge.Cuts user)")
    lines.append("  )")

    ds = board.GetDesignSettings()
    cl_mm = max(0.127, nm2mm(ds.GetSmallestClearanceValue()))
    tw_mm = max(0.15, nm2mm(ds.GetCurrentTrackWidth()))
    vd_mm = max(0.4, nm2mm(ds.GetCurrentViaSize()))
    vdr_mm = max(0.2, nm2mm(ds.GetCurrentViaDrill()))
    lines.append(f"  (setup (last_trace_width {tw_mm:.4f}) (trace_clearance {cl_mm:.4f}) (via_size {vd_mm:.4f}) (via_drill {vdr_mm:.4f}))")

    ni = board.GetNetInfo()
    net_names = {}
    for nc in range(ni.GetNetCount()):
        item = ni.GetNetItem(nc)
        if item:
            nm = item.GetNetname()
            net_names[nc] = nm
            lines.append(f'  (net {nc} "{nm}")')

    lines.append('  (net_class Default "Default net class"')
    lines.append(f"    (clearance {cl_mm:.4f})")
    lines.append(f"    (trace_width {tw_mm:.4f})")
    lines.append(f"    (via_dia {vd_mm:.4f})")
    lines.append(f"    (via_drill {vdr_mm:.4f})")
    lines.append(f"    (uvia_dia {vd_mm:.4f})")
    lines.append(f"    (uvia_drill {vdr_mm:.4f})")
    for nc, nm in net_names.items():
        if nc > 0 and nm:
            lines.append(f'    (add_net "{nm}")')
    lines.append("  )")

    for idx, fp in enumerate(board.GetFootprints()):
        ref = fp.GetReference().strip().replace(" ", "_") or f"FP{idx+1}"
        layer_name = board.GetLayerName(fp.GetLayer())
        pos = fp.GetPosition()
        ang = fp.GetOrientationDegrees()
        fx, fy = nm2mm(pos.x), nm2mm(pos.y)
        lines.append(f'  (module "FP:{ref}" (layer {layer_name}) (tedit 0) (tstamp 0)')
        lines.append(f"    (at {fx:.4f} {fy:.4f} {ang:.2f})")
        lines.append(f'    (fp_text reference "{ref}" (at 0 0) (layer F.SilkS))')
        for p in fp.Pads():
            pnum = p.GetNumber().strip() or "1"
            attr = p.GetAttribute()
            ptype = "thru_hole" if attr in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH) else "smd"
            shp_map = {
                pcbnew.PAD_SHAPE_CIRCLE: "circle",
                pcbnew.PAD_SHAPE_RECT: "rect",
                pcbnew.PAD_SHAPE_OVAL: "oval",
                pcbnew.PAD_SHAPE_ROUNDRECT: "rect",
            }
            pshape = shp_map.get(p.GetShape(), "rect")
            ppos = p.GetPosition()
            dx, dy = nm2mm(ppos.x - pos.x), nm2mm(ppos.y - pos.y)
            rad = math.radians(ang)
            lx = dx * math.cos(rad) - dy * math.sin(rad)
            ly = dx * math.sin(rad) + dy * math.cos(rad)
            pang = p.GetOrientationDegrees()
            sz = p.GetSize()
            sw, sh = max(0.1, nm2mm(sz.x)), max(0.1, nm2mm(sz.y))
            drill_str = ""
            if ptype == "thru_hole":
                dr = p.GetDrillSize()
                drill_str = f" (drill {max(0.1, nm2mm(dr.x)):.4f})"
                pl_str = "(layers *.Cu *.Mask)"
            else:
                pl = p.GetLayerSet()
                if pl.Contains(pcbnew.B_Cu) and not pl.Contains(pcbnew.F_Cu):
                    pl_str = f"(layers {bot_name} B.Paste B.Mask)"
                else:
                    pl_str = f"(layers {top_name} F.Paste F.Mask)"
            nc = p.GetNetCode()
            net_str = f' (net {nc} "{net_names.get(nc, "")}")' if nc > 0 else ""
            lines.append(
                f'    (pad "{pnum}" {ptype} {pshape} (at {lx:.4f} {ly:.4f} {pang:.2f}) '
                f"(size {sw:.4f} {sh:.4f}){drill_str} {pl_str}{net_str})"
            )
        lines.append("  )")

    # Extract Edge.Cuts bounding box with +1.0mm safety margin so edge pads stay inside PcbRouter grid
    bb = board.GetBoardEdgesBoundingBox()
    if bb.GetWidth() == 0 or bb.GetHeight() == 0:
        bb = board.ComputeBoundingBox(True)
    x0, y0 = nm2mm(bb.GetX()) - 1.0, nm2mm(bb.GetY()) - 1.0
    x1, y1 = nm2mm(bb.GetRight()) + 1.0, nm2mm(bb.GetBottom()) + 1.0
    pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for i in range(4):
        a, c = pts[i], pts[(i + 1) % 4]
        lines.append(
            f"  (gr_line (start {a[0]:.4f} {a[1]:.4f}) (end {c[0]:.4f} {c[1]:.4f}) (layer Edge.Cuts) (width 0.1))"
        )
    lines.append(")")
    with open(dst_pcb, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def extract_board_spec(board: pcbnew.BOARD, tag: str, src_path: str) -> dict:
    cu_ids = list(board.GetEnabledLayers().CuStack())
    cu_names = [board.GetLayerName(lid) for lid in cu_ids]
    lid_to_z = {lid: z for z, lid in enumerate(cu_ids)}
    num_layers = len(cu_ids)

    ds = board.GetDesignSettings()
    # Read effective default netclass rules
    cl_mm = max(0.127, nm2mm(ds.GetSmallestClearanceValue()))
    tw_mm = max(0.15, nm2mm(ds.GetCurrentTrackWidth()))
    vd_mm = max(0.4, nm2mm(ds.GetCurrentViaSize()))
    vdr_mm = max(0.2, nm2mm(ds.GetCurrentViaDrill()))
    try:
        nc_def = ds.GetDefault()
        cl_mm = max(cl_mm, nm2mm(nc_def.GetClearance()))
        tw_mm = max(0.127, nm2mm(nc_def.GetTrackWidth()))
        vd_mm = max(0.35, nm2mm(nc_def.GetViaDiameter()))
        vdr_mm = max(0.15, nm2mm(nc_def.GetViaDrill()))
    except Exception:
        pass
    hole_cl_mm = max(cl_mm, nm2mm(ds.m_HoleClearance)) if hasattr(ds, "m_HoleClearance") else cl_mm
    edge_cl_mm = max(cl_mm, nm2mm(ds.m_CopperEdgeClearance)) if hasattr(ds, "m_CopperEdgeClearance") else max(0.3, cl_mm)

    bb = board.GetBoardEdgesBoundingBox()
    if bb.GetWidth() == 0 or bb.GetHeight() == 0:
        bb = board.ComputeBoundingBox(True)
    bbox_mm = [nm2mm(bb.GetX()), nm2mm(bb.GetY()), nm2mm(bb.GetRight()), nm2mm(bb.GetBottom())]

    # Extract board outline polygon via KiCad's own SHAPE_POLY_SET
    outline_polys = []
    try:
        pset = pcbnew.SHAPE_POLY_SET()
        if board.GetBoardPolygonOutlines(pset):
            for idx in range(pset.OutlineCount()):
                poly = pset.Outline(idx)
                pts = [[nm2mm(poly.CPoint(k).x), nm2mm(poly.CPoint(k).y)] for k in range(poly.PointCount())]
                if len(pts) >= 3:
                    outline_polys.append(pts)
    except Exception:
        pass
    if not outline_polys:
        x0, y0, x1, y1 = bbox_mm
        outline_polys.append([[x0, y0], [x1, y0], [x1, y1], [x0, y1]])

    # Extract keepout rule areas AND non-pad copper graphics/text (PCB_SHAPE, PCB_TEXT, FP_SHAPE, FP_TEXT)
    keepouts = []
    copper_graphics = []
    for idx in range(board.GetAreaCount()):
        z = board.GetArea(idx)
        if z.GetIsRuleArea() and z.GetDoNotAllowTracks():
            ol = z.Outline()
            if ol.OutlineCount() > 0:
                poly = ol.Outline(0)
                pts = [[nm2mm(poly.CPoint(k).x), nm2mm(poly.CPoint(k).y)] for k in range(poly.PointCount())]
                z_layers = [lid_to_z[lid] for lid in cu_ids if z.GetLayerSet().Contains(lid)]
                keepouts.append({"points": pts, "layers": z_layers})

    def _collect_cu_drawing(item):
        try:
            lid = item.GetLayer()
        except Exception:
            return
        if lid not in lid_to_z:
            return
        try:
            dbb = item.GetBoundingBox()
        except Exception:
            return
        if dbb.GetWidth() <= 0 and dbb.GetHeight() <= 0:
            return
        gx0, gy0 = round(nm2mm(dbb.GetX()), 5), round(nm2mm(dbb.GetY()), 5)
        gx1, gy1 = round(nm2mm(dbb.GetRight()), 5), round(nm2mm(dbb.GetBottom()), 5)
        z_idx = lid_to_z[lid]
        copper_graphics.append({"bbox_mm": [gx0, gy0, gx1, gy1], "layers": [z_idx]})
        keepouts.append({"points": [[gx0, gy0], [gx1, gy0], [gx1, gy1], [gx0, gy1]], "layers": [z_idx]})

    for d in board.GetDrawings():
        _collect_cu_drawing(d)
    for fp in board.GetFootprints():
        try:
            for g in fp.GraphicalItems():
                _collect_cu_drawing(g)
        except Exception:
            pass

    # Extract ALL pads with exact KiCad coordinates, sizes, rotation, copper layers, net_name
    ni = board.GetNetInfo()
    pads = []
    for fp in board.GetFootprints():
        ref = fp.GetReference().strip()
        for pad in fp.Pads():
            pos = pad.GetPosition()
            sz = pad.GetSize()
            dr = pad.GetDrillSize()
            nc = pad.GetNetCode()
            net_name = ni.GetNetItem(nc).GetNetname() if nc > 0 and ni.GetNetItem(nc) else ""
            lset = pad.GetLayerSet()
            cu_z = [lid_to_z[lid] for lid in cu_ids if lset.Contains(lid)]
            attr = pad.GetAttribute()
            if attr in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH) or len(cu_z) > 1:
                ptype = "tht"
                cu_z = list(range(num_layers))
            elif (num_layers - 1) in cu_z and 0 not in cu_z:
                ptype = "smd_bot"
            else:
                ptype = "smd_top"
                if not cu_z:
                    cu_z = [0]
            # Exact axis-aligned bounding box + exact orientation & shape (prevents 45-deg AABB & BGA circle inflation)
            pbb = pad.GetBoundingBox()
            sh_enum = pad.GetShape()
            if sh_enum == pcbnew.PAD_SHAPE_CIRCLE:
                sh_str = "circle"
            elif sh_enum == pcbnew.PAD_SHAPE_OVAL:
                sh_str = "oval"
            else:
                sh_str = "rect"
            try:
                ang_deg = float(pad.GetOrientationDegrees())
            except Exception:
                ang_deg = 0.0
            pads.append({
                "ref": ref,
                "pad_num": pad.GetNumber().strip(),
                "net_name": net_name,
                "x_mm": round(nm2mm(pos.x), 6),
                "y_mm": round(nm2mm(pos.y), 6),
                "sx_mm": round(nm2mm(sz.x), 4),
                "sy_mm": round(nm2mm(sz.y), 4),
                "angle_deg": round(ang_deg, 3),
                "shape": sh_str,
                "drill_mm": round(max(nm2mm(dr.x), nm2mm(dr.y)), 4),
                "bbox_mm": [
                    round(nm2mm(pbb.GetX()), 5),
                    round(nm2mm(pbb.GetY()), 5),
                    round(nm2mm(pbb.GetRight()), 5),
                    round(nm2mm(pbb.GetBottom()), 5),
                ],
                "pad_type": ptype,
                "layers": cu_z,
            })

    return {
        "tag": tag,
        "src_path": src_path,
        "pcbnew_version": pcbnew.Version(),
        "num_layers": num_layers,
        "layer_names": cu_names,
        "bbox_mm": [round(v, 5) for v in bbox_mm],
        "outline_polys_mm": outline_polys,
        "keepouts": keepouts,
        "copper_graphics": copper_graphics,
        "rules_mm": {
            "trace_width_mm": round(tw_mm, 4),
            "clearance_mm": round(cl_mm, 4),
            "via_dia_mm": round(vd_mm, 4),
            "via_drill_mm": round(vdr_mm, 4),
            "hole_clearance_mm": round(hole_cl_mm, 4),
            "edge_clearance_mm": round(edge_cl_mm, 4),
        },
        "pads": pads,
    }


def cmd_prep(args):
    os.makedirs(args.out_dir, exist_ok=True)
    board = pcbnew.LoadBoard(args.input)

    # 1. Strip existing copper tracks, vias, and copper zones
    removed_tracks = 0
    for t in list(board.GetTracks()):
        board.Delete(t)
        removed_tracks += 1
    removed_zones = 0
    for idx in range(board.GetAreaCount() - 1, -1, -1):
        z = board.GetArea(idx)
        if not z.GetIsRuleArea():
            board.Delete(z)
            removed_zones += 1

    # 2. Filter power/GND and single-pad nets uniformly
    net_pads = {}
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            nc = pad.GetNetCode()
            if nc > 0:
                net_pads.setdefault(nc, []).append(pad)

    ni = board.GetNetInfo()
    zero_net = ni.GetNetItem(0)
    kept_nets = []
    filtered_pwr = []
    filtered_single = []
    for nc, pads in net_pads.items():
        item = ni.GetNetItem(nc)
        nm = item.GetNetname() if item else ""
        if len(pads) < 2:
            filtered_single.append(nm)
            for p in pads:
                p.SetNet(zero_net)
        elif is_power_or_ground(nm):
            filtered_pwr.append(nm)
            for p in pads:
                p.SetNet(zero_net)
        else:
            kept_nets.append((nm, len(pads)))

    # 3. Sanitize duplicate / empty / wildcard footprint references so Specctra DSN always exports cleanly
    seen_refs = set()
    fixed_refs = 0
    for idx, fp in enumerate(board.GetFootprints()):
        ref = fp.GetReference().strip()
        if not ref or ref in seen_refs or "*" in ref or " " in ref or '"' in ref:
            nr = f"FP{idx + 1}"
            while nr in seen_refs:
                nr += "_"
            fp.SetReference(nr)
            seen_refs.add(nr)
            fixed_refs += 1
        else:
            seen_refs.add(ref)

    unrouted_pcb = os.path.join(args.out_dir, f"{args.tag}.unrouted.kicad_pcb")
    dsn_path = os.path.join(args.out_dir, f"{args.tag}.dsn")
    k5_path = os.path.join(args.out_dir, f"{args.tag}.kicad5.kicad_pcb")
    spec_path = os.path.join(args.out_dir, f"{args.tag}.board_spec.json")
    drc_path = os.path.join(args.out_dir, f"{args.tag}.baseline.drc.json")

    board.Save(unrouted_pcb)
    dsn_ok = pcbnew.ExportSpecctraDSN(board, dsn_path)
    export_kicad5_minimal(board, k5_path)
    spec = extract_board_spec(board, args.tag, args.input)
    drc_base = run_kicad_drc(unrouted_pcb, drc_path, args.kicad_cli)
    spec["baseline_drc"] = drc_base
    spec["prep_stats"] = {
        "removed_tracks": removed_tracks,
        "removed_zones": removed_zones,
        "fixed_refs": fixed_refs,
        "kept_signal_nets": len(kept_nets),
        "kept_signal_pads": sum(c for _, c in kept_nets),
        "filtered_pwr_nets": len(filtered_pwr),
        "filtered_pwr_list": sorted(filtered_pwr),
        "filtered_single_pad_nets": len(filtered_single),
        "dsn_exported": bool(dsn_ok) and os.path.isfile(dsn_path),
    }
    with open(spec_path, "w", encoding="utf-8") as f:
        json.dump(spec, f, indent=2, ensure_ascii=False)

    print(json.dumps({
        "tag": args.tag,
        "layers": spec["num_layers"],
        "sig_nets": len(kept_nets),
        "sig_pads": sum(c for _, c in kept_nets),
        "pwr_filtered": len(filtered_pwr),
        "dsn_ok": spec["prep_stats"]["dsn_exported"],
        "baseline_unconnected": drc_base.get("unconnected_items", -1),
        "baseline_copper_drc": drc_base.get("routing_copper_violations", -1),
    }, ensure_ascii=False), flush=True)


def cmd_import_ses(args):
    board = pcbnew.LoadBoard(args.unrouted)
    ok = pcbnew.ImportSpecctraSES(board, args.ses)
    board.Save(args.out_pcb)
    metrics = measure_board_tracks(board)
    drc = run_kicad_drc(args.out_pcb, args.out_drc, args.kicad_cli)
    print(json.dumps({"import_ok": bool(ok), "tracks": metrics, "drc": drc}, ensure_ascii=False), flush=True)


def cmd_merge_tracks(args):
    b_orig = pcbnew.LoadBoard(args.unrouted)
    b_routed = pcbnew.LoadBoard(args.routed)
    ni_orig = b_orig.GetNetInfo()
    ni_routed = b_routed.GetNetInfo()
    copied = 0
    for t in list(b_routed.GetTracks()):
        dup = t.Duplicate()
        nc = t.GetNetCode()
        nname = ni_routed.GetNetItem(nc).GetNetname() if nc > 0 and ni_routed.GetNetItem(nc) else ""
        if nname:
            item = ni_orig.GetNetItem(nname)
            if item:
                dup.SetNet(item)
        b_orig.Add(dup)
        copied += 1
    b_orig.Save(args.out_pcb)
    metrics = measure_board_tracks(b_orig)
    drc = run_kicad_drc(args.out_pcb, args.out_drc, args.kicad_cli)
    print(json.dumps({"copied_items": copied, "tracks": metrics, "drc": drc}, ensure_ascii=False), flush=True)


def cmd_import_json(args):
    board = pcbnew.LoadBoard(args.unrouted)
    data = json.load(open(args.routes_json, "r", encoding="utf-8"))
    ni = board.GetNetInfo()
    layer_map = {board.GetLayerName(lid): lid for lid in board.GetEnabledLayers().CuStack()}

    tw_nm = pcbnew.FromMM(float(data["trace_width_mm"]))
    vd_nm = pcbnew.FromMM(float(data["via_dia_mm"]))
    vdr_nm = pcbnew.FromMM(float(data["via_drill_mm"]))

    missing_nets = set()
    for s in data["segments_mm"]:
        nname = s["net_name"]
        nitem = ni.GetNetItem(nname)
        if nitem is None:
            missing_nets.add(nname)
            continue
        x0, y0 = pcbnew.FromMM(s["x0"]), pcbnew.FromMM(s["y0"])
        x1, y1 = pcbnew.FromMM(s["x1"]), pcbnew.FromMM(s["y1"])
        if x0 == x1 and y0 == y1:
            continue
        tr = pcbnew.PCB_TRACK(board)
        tr.SetStart(pcbnew.VECTOR2I(x0, y0))
        tr.SetEnd(pcbnew.VECTOR2I(x1, y1))
        tr.SetWidth(pcbnew.FromMM(float(s.get("width_mm", data["trace_width_mm"]))))
        tr.SetLayer(layer_map[s["layer"]])
        tr.SetNet(nitem)
        board.Add(tr)

    for v in data["vias_mm"]:
        nname = v["net_name"]
        nitem = ni.GetNetItem(nname)
        if nitem is None:
            missing_nets.add(nname)
            continue
        via = pcbnew.PCB_VIA(board)
        via.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(v["x"]), pcbnew.FromMM(v["y"])))
        via.SetWidth(vd_nm)
        via.SetDrill(vdr_nm)
        via.SetViaType(pcbnew.VIATYPE_THROUGH)
        via.SetNet(nitem)
        board.Add(via)

    board.Save(args.out_pcb)
    metrics = measure_board_tracks(board)
    drc = run_kicad_drc(args.out_pcb, args.out_drc, args.kicad_cli)
    print(json.dumps({
        "missing_nets": sorted(missing_nets),
        "tracks": metrics,
        "drc": drc,
    }, ensure_ascii=False), flush=True)


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)

    p_prep = sub.add_parser("prep")
    p_prep.add_argument("--input", required=True)
    p_prep.add_argument("--out-dir", required=True)
    p_prep.add_argument("--tag", required=True)
    p_prep.add_argument("--kicad-cli", default="kicad-cli")

    p_ses = sub.add_parser("import-ses")
    p_ses.add_argument("--unrouted", required=True)
    p_ses.add_argument("--ses", required=True)
    p_ses.add_argument("--out-pcb", required=True)
    p_ses.add_argument("--out-drc", required=True)
    p_ses.add_argument("--kicad-cli", default="kicad-cli")

    p_mrg = sub.add_parser("merge-tracks")
    p_mrg.add_argument("--unrouted", required=True)
    p_mrg.add_argument("--routed", required=True)
    p_mrg.add_argument("--out-pcb", required=True)
    p_mrg.add_argument("--out-drc", required=True)
    p_mrg.add_argument("--kicad-cli", default="kicad-cli")

    p_js = sub.add_parser("import-json")
    p_js.add_argument("--unrouted", required=True)
    p_js.add_argument("--routes-json", required=True)
    p_js.add_argument("--out-pcb", required=True)
    p_js.add_argument("--out-drc", required=True)
    p_js.add_argument("--kicad-cli", default="kicad-cli")

    args = p.parse_args()
    if args.cmd == "prep":
        cmd_prep(args)
    elif args.cmd == "import-ses":
        cmd_import_ses(args)
    elif args.cmd == "merge-tracks":
        cmd_merge_tracks(args)
    elif args.cmd == "import-json":
        cmd_import_json(args)
    os._exit(0)


if __name__ == "__main__":
    main()
