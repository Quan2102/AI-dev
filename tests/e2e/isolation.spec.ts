import { expect, test } from "@playwright/test";
import { API, Learner } from "./api";

test("every record of a learner is invisible to another learner", async ({ request }) => {
  const an = await Learner.create(request);
  const binh = await Learner.create(request);

  const { id: workspace } = await an.json("POST", "/workspaces", { title: "Của An" });
  const upload = await (await an.upload(workspace)).json();
  const document = upload.document.id;
  await an.waitUntilReady(document);
  const { id: conversation } = await an.json("POST", `/workspaces/${workspace}/conversations`, {});
  const text = "Khóa công khai RSA gồm những gì?";
  const exchange = await an.json("POST", `/conversations/${conversation}/messages`, { text });
  expect(exchange.answer.status).toBe("answered");
  const quizOptions = { difficulty: "easy", count: 5, types: ["true_false"] };
  const { id: quiz } = await an.json("POST", `/workspaces/${workspace}/quizzes`, quizOptions);
  const { id: attempt } = await an.json("POST", `/quizzes/${quiz}/attempts`);

  const calls: [string, string, unknown?][] = [
    ["GET", `/workspaces/${workspace}`],
    ["PATCH", `/workspaces/${workspace}`, { title: "Của Bình" }],
    ["GET", `/workspaces/${workspace}/documents`],
    ["GET", `/documents/${document}?include=content,summaries`],
    ["GET", `/documents/${document}/source`],
    ["POST", `/documents/${document}/retry`],
    ["POST", `/documents/${document}/summaries`, { mode: "quick" }],
    ["GET", `/jobs/${upload.job_id}`],
    ["GET", `/workspaces/${workspace}/conversations`],
    ["POST", `/workspaces/${workspace}/conversations`, {}],
    ["GET", `/conversations/${conversation}/messages`],
    ["POST", `/conversations/${conversation}/messages`, { text }],
    ["GET", `/workspaces/${workspace}/quizzes`],
    ["POST", `/workspaces/${workspace}/quizzes`, quizOptions],
    ["POST", `/quizzes/${quiz}/attempts`],
    ["GET", `/attempts/${attempt}`],
    ["PATCH", `/attempts/${attempt}`, { answers: {} }],
    ["POST", `/attempts/${attempt}/submit`],
    ["GET", `/workspaces/${workspace}/mastery`],
    ["GET", `/workspaces/${workspace}/recommendations`],
    ["DELETE", `/documents/${document}`],
    ["DELETE", `/workspaces/${workspace}`],
  ];
  for (const [method, path, body] of calls) {
    const response = await binh.send(method, path, body);
    expect(response.status(), `${method} ${path}`).toBe(404);
    expect(await response.text()).not.toContain("RSA");
  }
  expect((await binh.upload(workspace)).status()).toBe(404);
  expect((await binh.json("GET", "/workspaces")).items).toEqual([]);
  expect(JSON.stringify(await binh.json("GET", "/me/export"))).not.toContain("RSA");

  // Nothing above changed what An has.
  expect((await an.json("GET", `/workspaces/${workspace}`)).title).toBe("Của An");
  expect((await an.json("GET", `/attempts/${attempt}`)).state).toBe("in_progress");
});

test("a source link works only as it was signed", async ({ request }) => {
  const an = await Learner.create(request);
  const { id: workspace } = await an.json("POST", "/workspaces", { title: "Tệp" });
  const { document } = await (await an.upload(workspace)).json();
  const { url } = await an.json("GET", `/documents/${document.id}/source`);
  const link = new URL(url, API);
  expect((await request.get(link.href)).status()).toBe(200);

  const [head, payload, signature] = link.href.split(".").slice(-3);
  const claims = JSON.parse(Buffer.from(payload!, "base64url").toString());
  const forged = Buffer.from(JSON.stringify({ ...claims, exp: claims.exp + 3600 }));
  const unsigned = Buffer.from(JSON.stringify({ alg: "none", typ: "JWT" })).toString("base64url");
  const start = link.href.slice(0, link.href.lastIndexOf("/") + 1);
  for (const token of [
    `${head!.split("/").pop()}.${forged.toString("base64url")}.${signature}`,
    `${unsigned}.${payload}.`,
    `${head!.split("/").pop()}.${payload}.`,
  ]) {
    expect((await request.get(start + token)).status()).toBe(404);
  }
});
