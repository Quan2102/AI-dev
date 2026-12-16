/** Lower-case and strip Vietnamese marks, so "mat ma" finds "Mật mã". */
export const fold = (text: string) =>
  text
    .toLowerCase()
    .replaceAll("đ", "d")
    .normalize("NFD")
    .replace(/\p{M}/gu, "");

/** The API numbers slides as pages. The file name tells which word to show. */
export const hasSlides = (filename?: string) => /\.pptx$/i.test(filename ?? "");
