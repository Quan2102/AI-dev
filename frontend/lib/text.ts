/** Lower-case and strip Vietnamese marks, so "mat ma" finds "Mật mã". */
export const fold = (text: string) =>
  text
    .toLowerCase()
    .replaceAll("đ", "d")
    .normalize("NFD")
    .replace(/\p{M}/gu, "");
