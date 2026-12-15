export const THEME_KEY = "sf-theme-v2";

/** Runs before first paint. The product is dark until somebody chooses another theme. */
export const THEME_SCRIPT = `try{var t=localStorage.getItem("${THEME_KEY}");document.documentElement.dataset.theme=t==="light"||(t==="system"&&!matchMedia("(prefers-color-scheme: dark)").matches)?"light":"dark"}catch(e){}`;
