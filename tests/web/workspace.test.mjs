import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { JSDOM } from "jsdom";

const read = (f) =>
  readFileSync(new URL("../../" + f, import.meta.url), "utf8");
const tick = () => new Promise((resolve) => setTimeout(resolve, 10));

async function open() {
  const dom = new JSDOM(read("studio/static/index.html"), {
    runScripts: "outside-only",
    url: "http://127.0.0.1:7823",
  });
  const w = dom.window,
    doc = w.document;
  const project = JSON.parse(read("sample/campaign.json"));
  project.active = project.history.map((h) => h.id);
  const db = {
    "/api/projects": {
      projects: [{ id: "studio", title: project.title }],
      codex: true,
    },
    "/api/studio": project,
    "/api/studio/brief": { shoot: "Ready to film", prompt: "Draft" },
  };
  w.fetch = async (url, o = {}) => {
    if (o.method === "PUT") {
      Object.assign(project, JSON.parse(o.body));
      project.rev++;
      project.active = [];
    }
    if (url.includes("/compare/"))
      return {
        ok: true,
        json: () => ({ same_middle: true, beats: [], palettes: [[], []] }),
      };
    assert.ok(db[url], url);
    return { ok: true, json: () => structuredClone(db[url]) };
  };
  w.structuredClone = structuredClone;
  w.HTMLDialogElement.prototype.showModal = function () {
    this.open = true;
  };
  w.HTMLDialogElement.prototype.close = function () {
    this.open = false;
  };
  w.eval(read("studio/static/app.js"));
  await tick();
  const choose = async (action, id) => {
    const n = Array.from(doc.querySelectorAll("[data-act]")).find(
      (b) => b.dataset.act === action && (!id || b.dataset.id === id),
    );
    assert.ok(n, action);
    n.click();
    await tick();
  };
  return { w, doc, choose, project };
}

test("chooses a rendered hook, changes an ending, edits a line safely", async (t) => {
  const { w, doc, choose, project } = await open();
  t.after(() => w.close());
  assert.equal(doc.querySelectorAll(".openings article").length, 3);
  await choose("pick", "B");
  assert.match(doc.querySelector("#viewlabel").textContent, /CUT B1/);
  await choose("pick", "2");
  assert.match(doc.querySelector("#render").textContent, /B2/);
  await choose("beat", "proof");
  const line = doc.querySelector("#line");
  line.value = "<img onerror=bad()> Honest demonstration";
  doc.querySelector("#dialogform").requestSubmit();
  await tick();
  assert.equal(project.beats.proof.line, line.value);
  assert.equal(doc.querySelectorAll("[onerror]").length, 0);
  assert.match(doc.querySelector(".beats").textContent, /Honest demonstration/);
});

test("opens all workspace panels and comparison", async (t) => {
  const { w, doc, choose } = await open();
  t.after(() => w.close());
  for (const tab of ["brief", "refs", "takes", "script", "exports"]) {
    await choose("tab", tab);
    assert.ok(doc.querySelector("#panel").textContent.trim().length > 20);
  }
  await choose("compare");
  doc.querySelector("#dialogform").requestSubmit();
  await tick();
  assert.equal(doc.querySelectorAll(".pair video").length, 2);
  await choose("close");
  await choose("tab", "script");
  await choose("shoot");
  assert.equal(doc.querySelector("#shots").value, "Ready to film");
});

test("pasted drafts require review before application", async (t) => {
  const { w, doc, choose, project } = await open();
  t.after(() => w.close());
  await choose("writer");
  const data = Object.fromEntries(
    Object.keys(project.beats).map((k) => [
      k,
      { line: "New hook " + k, shot: "Desk" },
    ]),
  );
  doc.querySelector("#paste").value = JSON.stringify(data);
  await choose("paste");
  assert.notEqual(project.beats.A.line, "New hook A");
  doc.querySelector("#dialogform").requestSubmit();
  await tick();
  assert.equal(project.beats.A.line, "New hook A");
});
