import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { act } from "react";
import { describe, expect, it } from "vitest";
import Landing from "@/app/page";
import { CitedText } from "@/components/sources/cited-text";
import { translate } from "@/lib/i18n";
import { en } from "@/lib/i18n/en";
import { vi as viMessages } from "@/lib/i18n/vi";
import { getLocale, setLocale, setTheme } from "@/lib/preferences";

const placeholders = (text: string) => [...text.matchAll(/\{\w+\}/g)].map(String).sort();

describe("translations", () => {
  it("use the same placeholders in both languages", () => {
    for (const key of Object.keys(viMessages) as (keyof typeof viMessages)[]) {
      expect(placeholders(en[key]), key).toEqual(placeholders(viMessages[key]));
    }
  });

  it("fill parameters and default to Vietnamese", () => {
    expect(getLocale()).toBe("vi");
    expect(translate("vi", "source.page", { page: 4 })).toBe("trang 4");
  });
});

describe("theme", () => {
  it("is applied to the document", () => {
    setTheme("dark");
    expect(document.documentElement.dataset.theme).toBe("dark");
    setTheme("light");
    expect(document.documentElement.dataset.theme).toBe("light");
  });
});

describe("CitedText", () => {
  it("turns known markers into buttons and drops unknown ones", async () => {
    const chosen: number[] = [];
    render(<CitedText text="Một [1], hai [9]." numbers={[1]} onSelect={(n) => chosen.push(n)} />);
    await userEvent.click(screen.getByRole("button", { name: "Nguồn 1" }));
    expect(chosen).toEqual([1]);
    expect(screen.queryByText(/\[9\]/)).toBeNull();
  });

  it("shows markup in the text as plain characters", () => {
    const { container } = render(
      <CitedText text={'<img src=x onerror="alert(1)">'} numbers={[]} onSelect={() => {}} />,
    );
    expect(container.querySelector("img")).toBeNull();
    expect(container).toHaveTextContent("<img src=x");
  });
});

describe("landing page", () => {
  it("switches language and links to registration", () => {
    render(<Landing />);
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("Học từ chính tài liệu");
    act(() => setLocale("en"));
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("Learn from your own");
    expect(screen.getByRole("link", { name: "Create account" })).toHaveAttribute(
      "href",
      expect.stringMatching(/^\/register/),
    );
  });
});
