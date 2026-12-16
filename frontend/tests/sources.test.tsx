import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { CitationNote } from "@/components/sources/citation-notes";
import { renderPage } from "./helpers";

const citation = {
  number: 1,
  chunk_id: "c1",
  document_id: "d1",
  page_start: 3,
  page_end: 3,
  section: "Khóa RSA",
  quote: "RSA là hệ mật mã khóa công khai.",
};

describe("citation location", () => {
  it.each([
    ["bai-1.pptx", "slide 3"],
    ["bai-1.pdf", "trang 3"],
  ])("names the place in %s", (filename, place) => {
    renderPage(<CitationNote citation={{ ...citation, filename }} active={false} />);
    expect(screen.getByRole("listitem")).toHaveTextContent(`[1] ${filename}, ${place}`);
  });
});
