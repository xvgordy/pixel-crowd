// The Mac window loads the page from a file, where separate module scripts are blocked. So everything goes into one page.
import { readdirSync, readFileSync, writeFileSync } from "node:fs";
const dir = "dist/assets/", of = (x) => readdirSync(dir).filter((f) => f.endsWith(x)).map((f) => readFileSync(dir + f, "utf8")).join("\n");
const html = readFileSync("dist/index.html", "utf8").replace(/<script[\s\S]*?<\/script>/g, "").replace(/<link[^>]*>/g, "")
  .replace("</head>", () => `<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline' 'unsafe-eval'; style-src 'unsafe-inline'; font-src data:; img-src data:; connect-src __DEV__">\n<style>${of(".css")}</style></head>`)
  .replace("</body>", () => `<script>${of(".js").replaceAll("</script", "<\\/script")}</script></body>`);
writeFileSync("dist/crowd-dev.html", html.replace("__DEV__", "'self'"));
writeFileSync("dist/crowd.html", html.replace("connect-src __DEV__", "connect-src 'none'"));
console.log("dist/crowd.html", Math.round(html.length / 1024), "kB");
