const mermaid = require('mermaid').default;
const fs = require('fs');
const { JSDOM } = require('jsdom');
const DOMPurify = require('dompurify');

const dom = new JSDOM('<!DOCTYPE html><html><body></body></html>', {
  url: 'http://localhost',
  pretendToBeVisual: true,
});

global.window = dom.window;
global.document = dom.window.document;
global.navigator = dom.window.navigator;
global.HTMLElement = dom.window.HTMLElement;
global.SVGElement = dom.window.SVGElement;

class CSSStyleSheet {
  constructor() { this.cssRules = []; }
  insertRule(rule, index) { this.cssRules.push(rule); return index || 0; }
  deleteRule(index) { this.cssRules.splice(index, 1); }
}
global.CSSStyleSheet = CSSStyleSheet;

const purify = DOMPurify(dom.window);
global.window.DOMPurify = purify;

mermaid.initialize({
  startOnLoad: false,
  theme: 'default',
  maxTextSize: 100000,
  themeVariables: {
    primaryColor: '#007AFF',
    primaryTextColor: '#1A1A1A',
    primaryBorderColor: '#E5E5E5',
    lineColor: '#007AFF',
    secondaryColor: '#F2F2F7',
    tertiaryColor: '#F8F9FA',
    fontSize: '14px',
  },
});

async function render(inputPath, outputPath) {
  const code = fs.readFileSync(inputPath, 'utf-8').trim();
  try {
    const { svg } = await mermaid.render('mermaid-svg', code);
    fs.writeFileSync(outputPath, svg, 'utf-8');
    console.log(`OK: ${inputPath} -> ${outputPath}`);
  } catch (e) {
    console.error(`FAIL: ${inputPath} - ${e.message}`);
    process.exit(1);
  }
}

render(process.argv[2], process.argv[3]);
