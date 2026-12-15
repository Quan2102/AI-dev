import { randomUUID } from "node:crypto";
import { type APIRequestContext, type APIResponse, expect } from "@playwright/test";

export const API = process.env.API_URL ?? "http://localhost:8000";

const LESSON = [
  "Khóa công khai RSA gồm số mũ e và modulus n.",
  "Khóa bí mật RSA gồm số mũ d và phải được giữ kín.",
  "Hàm băm mật mã tạo ra giá trị băm có độ dài cố định.",
  "Chữ ký số được tạo bằng khóa bí mật của người gửi.",
  "Người nhận kiểm tra chữ ký bằng khóa công khai của người gửi.",
  "Mã hóa đối xứng dùng chung một khóa cho cả hai chiều.",
  "AES xử lý dữ liệu theo từng khối dài 128 bit.",
].join("\n\n");

/** One learner who talks to the API directly, as an attacker would. */
export class Learner {
  private constructor(
    private readonly http: APIRequestContext,
    private readonly token: string,
  ) {}

  static async create(http: APIRequestContext): Promise<Learner> {
    const response = await http.post(`${API}/demo/auth/sign-up`, {
      data: { email: `e2e-${randomUUID()}@example.com`, password: "e2e-only-password" },
    });
    expect(response.status()).toBe(201);
    const learner = new Learner(http, (await response.json()).access_token);
    expect((await learner.send("PATCH", "/me", { consent: true })).status()).toBe(200);
    return learner;
  }

  send(method: string, path: string, data?: unknown): Promise<APIResponse> {
    const headers = { Authorization: `Bearer ${this.token}` };
    return this.http.fetch(`${API}/api/v1${path}`, { method, headers, data });
  }

  async json(method: string, path: string, data?: unknown) {
    const response = await this.send(method, path, data);
    expect(response.ok(), `${method} ${path}: ${response.status()}`).toBe(true);
    return response.json();
  }

  upload(workspaceId: string, name = "bai-giang.txt", text = LESSON): Promise<APIResponse> {
    return this.http.post(`${API}/api/v1/workspaces/${workspaceId}/documents`, {
      headers: { Authorization: `Bearer ${this.token}` },
      multipart: { file: { name, mimeType: "text/plain", buffer: Buffer.from(text) } },
    });
  }

  async waitUntilReady(documentId: string): Promise<void> {
    await expect
      .poll(async () => (await this.json("GET", `/documents/${documentId}`)).status, {
        timeout: 60_000,
      })
      .toBe("ready");
  }
}
