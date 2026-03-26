#!/usr/bin/env node
/**
 * vSphere 巡检报告生成器
 * 读取 JSON 数据 -> 生成专业 Word 报告
 */
const fs   = require('fs');
const path = require('path');
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  Header, Footer, AlignmentType, HeadingLevel, BorderStyle, WidthType,
  ShadingType, VerticalAlign, PageNumber, LevelFormat, PageBreak,
  TabStopType, TabStopPosition
} = require('docx');

const reportData = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));

// ─── 颜色常量 ───────────────────────────────
const COLOR = {
  primary:  "1E5FA8",
  dark:     "1A3A5C",
  ok:       "2E7D32",
  warn:     "E65100",
  critical: "B71C1C",
  bg_head:  "1E5FA8",
  bg_alt:   "EBF2FA",
  bg_warn:  "FFF3E0",
  bg_crit:  "FFEBEE",
  bg_ok:    "E8F5E9",
  gray:     "607080",
  border:   "BBCCDD",
  white:    "FFFFFF",
};

// ─── 工具函数 ────────────────────────────────
const cell = (text, opts = {}) => new TableCell({
  width:   { size: opts.w || 2000, type: WidthType.DXA },
  shading: { fill: opts.fill || "FFFFFF", type: ShadingType.CLEAR },
  verticalAlign: VerticalAlign.CENTER,
  borders: tableBorders(opts.borderColor || COLOR.border),
  margins: { top: 80, bottom: 80, left: 120, right: 120 },
  children: [new Paragraph({
    alignment: opts.align || AlignmentType.LEFT,
    children: [new TextRun({
      text: String(text),
      size: opts.size || 20,
      bold: opts.bold || false,
      color: opts.color || "000000",
      font: "Arial",
    })]
  })]
});

const hCell = (text, w) => cell(text, { w, fill: COLOR.bg_head, bold: true, color: COLOR.white, size: 20 });

function tableBorders(c) {
  const s = { style: BorderStyle.SINGLE, size: 4, color: c };
  return { top: s, bottom: s, left: s, right: s };
}

function heading(text, level) {
  const sizes = { 1: 36, 2: 28, 3: 24 };
  const colors = { 1: COLOR.dark, 2: COLOR.primary, 3: COLOR.primary };
  return new Paragraph({
    heading: level === 1 ? HeadingLevel.HEADING_1 : level === 2 ? HeadingLevel.HEADING_2 : HeadingLevel.HEADING_3,
    spacing: { before: level === 1 ? 320 : 240, after: 160 },
    children: [new TextRun({ text, bold: true, size: sizes[level], color: colors[level], font: "Arial" })]
  });
}

function para(text, opts = {}) {
  return new Paragraph({
    spacing: { before: 60, after: 60 },
    alignment: opts.align || AlignmentType.LEFT,
    children: [new TextRun({
      text, size: opts.size || 20,
      bold: opts.bold || false,
      color: opts.color || "333333",
      font: "Arial",
      italics: opts.italic || false,
    })]
  });
}

function kv(key, val) {
  return new Paragraph({
    spacing: { before: 40, after: 40 },
    children: [
      new TextRun({ text: key + "：", bold: true, size: 20, color: COLOR.gray, font: "Arial" }),
      new TextRun({ text: String(val), size: 20, color: "111111", font: "Arial" }),
    ]
  });
}

function hr() {
  return new Paragraph({
    spacing: { before: 80, after: 80 },
    border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: COLOR.border } },
    children: [new TextRun({ text: "", size: 4 })]
  });
}

function statusColor(s) {
  return s === "ok" ? COLOR.ok : s === "warning" ? COLOR.warn : COLOR.critical;
}
function statusCN(s) {
  return s === "ok" ? "正常" : s === "warning" ? "警告" : "严重";
}
function statusFill(s) {
  return s === "ok" ? COLOR.bg_ok : s === "warning" ? COLOR.bg_warn : COLOR.bg_crit;
}

// ─── 封面 ─────────────────────────────────────
function makeCover(d) {
  const scoreColor = d.score >= 85 ? COLOR.ok : d.score >= 65 ? COLOR.warn : COLOR.critical;
  return [
    new Paragraph({ spacing: { before: 2000 } }),
    new Paragraph({
      alignment: AlignmentType.CENTER,
      children: [new TextRun({ text: "VMware vSphere", bold: true, size: 56, color: COLOR.primary, font: "Arial" })]
    }),
    new Paragraph({
      alignment: AlignmentType.CENTER,
      children: [new TextRun({ text: "AI 智能巡检报告", bold: true, size: 64, color: COLOR.dark, font: "Arial" })]
    }),
    new Paragraph({ spacing: { before: 200 } }),
    hr(),
    new Paragraph({ spacing: { before: 120 } }),
    new Paragraph({
      alignment: AlignmentType.CENTER,
      children: [new TextRun({ text: `健康评分：${d.score} 分（${d.grade}）`, bold: true, size: 36, color: scoreColor, font: "Arial" })]
    }),
    new Paragraph({ spacing: { before: 400 } }),
    new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: `巡检目标：${d.vcenter}`, size: 22, color: COLOR.gray, font: "Arial" })] }),
    new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: `巡检时间：${d.start_time}  至  ${d.end_time}`, size: 22, color: COLOR.gray, font: "Arial" })] }),
    new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: `耗时：${d.duration_sec} 秒    共检查 ${d.total} 项`, size: 22, color: COLOR.gray, font: "Arial" })] }),
    new Paragraph({ spacing: { before: 800 } }),
    new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: `生成日期：${new Date().toLocaleDateString('zh-CN')}`, size: 20, color: COLOR.gray, font: "Arial", italics: true })] }),
    new Paragraph({ children: [new PageBreak()] }),
  ];
}

// ─── 总览表 ──────────────────────────────────
function makeSummary(d) {
  const scoreColor = d.score >= 85 ? COLOR.ok : d.score >= 65 ? COLOR.warn : COLOR.critical;
  const rows = [
    new TableRow({ children: [hCell("巡检指标", 3000), hCell("数值", 3000), hCell("说明", 3360)] }),
    new TableRow({ children: [
      cell("巡检目标", { w: 3000, fill: COLOR.bg_alt, bold: true }),
      cell(d.vcenter, { w: 3000 }),
      cell("vCenter Server 地址", { w: 3360, color: COLOR.gray }),
    ]}),
    new TableRow({ children: [
      cell("健康评分", { w: 3000, fill: COLOR.bg_alt, bold: true }),
      cell(`${d.score} 分（${d.grade}）`, { w: 3000, bold: true, color: scoreColor }),
      cell("满分 100，按问题严重性扣分", { w: 3360, color: COLOR.gray }),
    ]}),
    new TableRow({ children: [
      cell("巡检项目", { w: 3000, fill: COLOR.bg_alt, bold: true }),
      cell(`${d.total} 项`, { w: 3000 }),
      cell("覆盖计算/存储/网络/安全/高可用", { w: 3360, color: COLOR.gray }),
    ]}),
    new TableRow({ children: [
      cell("✓ 正常", { w: 3000, fill: COLOR.bg_ok, bold: true, color: COLOR.ok }),
      cell(`${d.ok_count} 项`, { w: 3000, color: COLOR.ok, bold: true }),
      cell("无需处理", { w: 3360, color: COLOR.gray }),
    ]}),
    new TableRow({ children: [
      cell("⚠ 警告", { w: 3000, fill: COLOR.bg_warn, bold: true, color: COLOR.warn }),
      cell(`${d.warning_count} 项`, { w: 3000, color: COLOR.warn, bold: true }),
      cell("建议在两周内处理", { w: 3360, color: COLOR.gray }),
    ]}),
    new TableRow({ children: [
      cell("✗ 严重", { w: 3000, fill: COLOR.bg_crit, bold: true, color: COLOR.critical }),
      cell(`${d.critical_count} 项`, { w: 3000, color: COLOR.critical, bold: true }),
      cell("需立即处理，存在生产风险", { w: 3360, color: COLOR.gray }),
    ]}),
    new TableRow({ children: [
      cell("巡检用时", { w: 3000, fill: COLOR.bg_alt, bold: true }),
      cell(`${d.duration_sec} 秒`, { w: 3000 }),
      cell(`${d.start_time} → ${d.end_time}`, { w: 3360, color: COLOR.gray }),
    ]}),
  ];
  return [
    heading("1. 巡检概述", 1),
    new Table({ width: { size: 9360, type: WidthType.DXA }, columnWidths: [3000, 3000, 3360], rows }),
  ];
}

// ─── 问题清单 ────────────────────────────────
function makeFindings(d) {
  const crits   = d.findings.filter(f => f.status === "critical");
  const warns   = d.findings.filter(f => f.status === "warning");
  const allFindings = [...crits, ...warns];

  const headerRow = new TableRow({ children: [
    hCell("严重性", 1200), hCell("类别", 1440), hCell("检查项", 2000),
    hCell("发现问题", 2560), hCell("建议措施", 2160),
  ]});

  const rows = [headerRow, ...allFindings.map((f, i) => new TableRow({
    children: [
      cell(statusCN(f.status), { w: 1200, fill: statusFill(f.status), bold: true, color: statusColor(f.status), align: AlignmentType.CENTER }),
      cell(f.category, { w: 1440, fill: i % 2 === 0 ? "F7FAFE" : "FFFFFF" }),
      cell(f.name,     { w: 2000, fill: i % 2 === 0 ? "F7FAFE" : "FFFFFF", bold: true }),
      cell(f.detail,   { w: 2560, fill: i % 2 === 0 ? "F7FAFE" : "FFFFFF" }),
      cell(f.recommendation, { w: 2160, fill: i % 2 === 0 ? "F7FAFE" : "FFFFFF", color: COLOR.gray }),
    ]
  }))];

  return [
    new Paragraph({ spacing: { before: 200 } }),
    heading("2. 发现的问题", 1),
    para(`本次巡检共发现 ${allFindings.length} 个需要关注的问题，其中严重 ${crits.length} 项、警告 ${warns.length} 项，请按优先级处理。`, { size: 20 }),
    new Paragraph({ spacing: { before: 120 } }),
    new Table({ width: { size: 9360, type: WidthType.DXA }, columnWidths: [1200, 1440, 2000, 2560, 2160], rows }),
  ];
}

// ─── 详细分析（每个问题展开）────────────────
function makeDetails(d) {
  const crits = d.findings.filter(f => f.status === "critical");
  const warns = d.findings.filter(f => f.status === "warning");
  const allFindings = [...crits, ...warns];

  const items = allFindings.map((f, idx) => {
    const sc = statusColor(f.status);
    const sf = statusFill(f.status);
    return [
      new Paragraph({ spacing: { before: 160 } }),
      new Paragraph({
        children: [
          new TextRun({ text: `${idx + 1}. `, bold: true, size: 22, color: sc, font: "Arial" }),
          new TextRun({ text: f.name, bold: true, size: 22, color: COLOR.dark, font: "Arial" }),
          new TextRun({ text: `  【${statusCN(f.status)}】`, bold: true, size: 20, color: sc, font: "Arial" }),
        ]
      }),
      new Table({
        width: { size: 9360, type: WidthType.DXA },
        columnWidths: [1800, 7560],
        rows: [
          new TableRow({ children: [
            cell("类别", { w: 1800, fill: COLOR.bg_alt, bold: true }),
            cell(f.category, { w: 7560 }),
          ]}),
          new TableRow({ children: [
            cell("受影响对象", { w: 1800, fill: COLOR.bg_alt, bold: true }),
            cell(f.target || "—", { w: 7560 }),
          ]}),
          new TableRow({ children: [
            cell("问题详情", { w: 1800, fill: sf, bold: true, color: sc }),
            cell(f.detail, { w: 7560 }),
          ]}),
          ...(f.metric ? [new TableRow({ children: [
            cell("指标数值", { w: 1800, fill: COLOR.bg_alt, bold: true }),
            cell(f.metric, { w: 7560 }),
          ]})] : []),
          new TableRow({ children: [
            cell("建议措施", { w: 1800, fill: COLOR.bg_alt, bold: true }),
            cell(f.recommendation, { w: 7560, color: COLOR.ok }),
          ]}),
        ]
      }),
    ];
  });

  return [
    new Paragraph({ spacing: { before: 240 } }),
    heading("3. 问题详细分析", 1),
    ...items.flat(),
  ];
}

// ─── 主机资源表 ──────────────────────────────
function makeHosts(d) {
  const headerRow = new TableRow({ children: [
    hCell("主机名称", 2800), hCell("CPU 使用率", 1400), hCell("内存使用率", 1400),
    hCell("存储使用率", 1400), hCell("VM 数量", 1000), hCell("ESXi 版本", 1760),
  ]});

  const rows = [headerRow, ...d.hosts.map((h, i) => {
    const cpuC = h.cpu_pct > 70 ? COLOR.critical : h.cpu_pct > 50 ? COLOR.warn : COLOR.ok;
    const memC = h.mem_pct > 85 ? COLOR.critical : h.mem_pct > 70 ? COLOR.warn : COLOR.ok;
    const stC  = h.store_pct > 85 ? COLOR.critical : h.store_pct > 70 ? COLOR.warn : COLOR.ok;
    const rowFill = i % 2 === 0 ? "F7FAFE" : "FFFFFF";
    return new TableRow({ children: [
      cell(h.name,         { w: 2800, fill: rowFill, bold: true }),
      cell(`${h.cpu_pct.toFixed(1)}%`,   { w: 1400, fill: rowFill, color: cpuC, bold: h.cpu_pct > 50, align: AlignmentType.CENTER }),
      cell(`${h.mem_pct.toFixed(1)}%`,   { w: 1400, fill: rowFill, color: memC, bold: h.mem_pct > 70, align: AlignmentType.CENTER }),
      cell(`${h.store_pct.toFixed(1)}%`, { w: 1400, fill: rowFill, color: stC,  bold: h.store_pct > 70, align: AlignmentType.CENTER }),
      cell(String(h.vm_count),           { w: 1000, fill: rowFill, align: AlignmentType.CENTER }),
      cell(h.esxi_version.split(' ')[0], { w: 1760, fill: rowFill, color: COLOR.gray, size: 18 }),
    ]});
  })];

  return [
    new Paragraph({ spacing: { before: 240 } }),
    heading("4. 主机资源概览", 1),
    new Table({ width: { size: 9360, type: WidthType.DXA }, columnWidths: [2800, 1400, 1400, 1400, 1000, 1760], rows }),
  ];
}

// ─── 完整巡检结果 ────────────────────────────
function makeAllChecks(d) {
  const grouped = {};
  d.checks.forEach(c => {
    if (!grouped[c.category]) grouped[c.category] = [];
    grouped[c.category].push(c);
  });

  const sections = Object.entries(grouped).map(([cat, items]) => {
    const hRow = new TableRow({ children: [hCell("检查项", 3000), hCell("结果", 1200), hCell("详情", 5160)] });
    const dRows = items.map((c, i) => new TableRow({ children: [
      cell(c.name, { w: 3000, fill: i % 2 === 0 ? "F7FAFE" : "FFFFFF" }),
      cell(statusCN(c.status), { w: 1200, fill: statusFill(c.status), color: statusColor(c.status), bold: true, align: AlignmentType.CENTER }),
      cell(c.detail, { w: 5160, fill: i % 2 === 0 ? "F7FAFE" : "FFFFFF", color: COLOR.gray }),
    ]}));
    return [
      heading(cat, 2),
      new Table({ width: { size: 9360, type: WidthType.DXA }, columnWidths: [3000, 1200, 5160], rows: [hRow, ...dRows] }),
    ];
  });

  return [
    new Paragraph({ spacing: { before: 240 } }),
    heading("5. 完整巡检结果", 1),
    ...sections.flat(),
  ];
}

// ─── 整改建议优先级 ──────────────────────────
function makeActions(d) {
  const crits = d.findings.filter(f => f.status === "critical");
  const warns = d.findings.filter(f => f.status === "warning");

  const critRows = crits.map((f, i) => new TableRow({ children: [
    cell(`P${i+1}`, { w: 600, fill: COLOR.bg_crit, bold: true, color: COLOR.critical, align: AlignmentType.CENTER }),
    cell(f.name, { w: 2200, fill: "FFF8F8", bold: true }),
    cell(f.target || "—", { w: 1800, fill: "FFF8F8" }),
    cell("立即处理（24h 内）", { w: 1560, fill: "FFF8F8", color: COLOR.critical, bold: true }),
    cell(f.recommendation, { w: 3200, fill: "FFF8F8", color: COLOR.gray }),
  ]}));

  const warnRows = warns.map((f, i) => new TableRow({ children: [
    cell(`W${i+1}`, { w: 600, fill: COLOR.bg_warn, bold: true, color: COLOR.warn, align: AlignmentType.CENTER }),
    cell(f.name, { w: 2200, fill: "FFFDF5", bold: true }),
    cell(f.target || "—", { w: 1800, fill: "FFFDF5" }),
    cell("两周内处理", { w: 1560, fill: "FFFDF5", color: COLOR.warn }),
    cell(f.recommendation, { w: 3200, fill: "FFFDF5", color: COLOR.gray }),
  ]}));

  const headerRow = new TableRow({ children: [
    hCell("优先级", 600), hCell("问题名称", 2200), hCell("影响对象", 1800),
    hCell("处理时限", 1560), hCell("整改措施", 3200),
  ]});

  return [
    new Paragraph({ spacing: { before: 240 } }),
    heading("6. 整改优先级建议", 1),
    para("请按以下优先级处理发现的问题，严重问题需立即响应，警告问题在两周内完成。"),
    new Paragraph({ spacing: { before: 120 } }),
    new Table({
      width: { size: 9360, type: WidthType.DXA },
      columnWidths: [600, 2200, 1800, 1560, 3200],
      rows: [headerRow, ...critRows, ...warnRows],
    }),
  ];
}

// ─── 组装文档 ────────────────────────────────
function buildDoc(d) {
  const allContent = [
    ...makeCover(d),
    ...makeSummary(d),
    ...makeFindings(d),
    ...makeDetails(d),
    ...makeHosts(d),
    ...makeAllChecks(d),
    ...makeActions(d),
  ];

  return new Document({
    styles: {
      default: { document: { run: { font: "Arial", size: 20 } } },
      paragraphStyles: [
        { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
          run: { size: 36, bold: true, font: "Arial", color: COLOR.dark },
          paragraph: { spacing: { before: 320, after: 160 }, outlineLevel: 0,
            border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: COLOR.primary, space: 4 } } } },
        { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
          run: { size: 28, bold: true, font: "Arial", color: COLOR.primary },
          paragraph: { spacing: { before: 240, after: 120 }, outlineLevel: 1 } },
      ]
    },
    sections: [{
      properties: {
        page: { size: { width: 12240, height: 15840 }, margin: { top: 1080, right: 1080, bottom: 1080, left: 1080 } }
      },
      headers: {
        default: new Header({ children: [new Paragraph({
          border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: COLOR.primary, space: 4 } },
          children: [new TextRun({ text: `VMware vSphere AI 巡检报告  |  ${d.vcenter}  |  ${d.start_time}`, size: 16, color: COLOR.gray, font: "Arial" })]
        })] })
      },
      footers: {
        default: new Footer({ children: [new Paragraph({
          alignment: AlignmentType.CENTER,
          border: { top: { style: BorderStyle.SINGLE, size: 4, color: COLOR.border, space: 4 } },
          children: [
            new TextRun({ text: `本报告由 vSphere AI 巡检系统自动生成  |  评分：${d.score} 分（${d.grade}）`, size: 16, color: COLOR.gray, font: "Arial" }),
          ]
        })] })
      },
      children: allContent,
    }]
  });
}

// ─── 主程序 ──────────────────────────────────
const outPath = process.argv[3];
Packer.toBuffer(buildDoc(reportData)).then(buf => {
  fs.writeFileSync(outPath, buf);
  console.log("OK:" + outPath);
}).catch(e => {
  console.error("ERROR:" + e.message);
  process.exit(1);
});
