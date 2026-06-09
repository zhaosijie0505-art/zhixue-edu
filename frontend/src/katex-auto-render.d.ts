declare module "katex/contrib/auto-render" {
  interface RenderMathOptions {
    delimiters?: { left: string; right: string; display: boolean }[];
    throwOnError?: boolean;
    [key: string]: unknown;
  }
  export default function renderMathInElement(el: HTMLElement, options?: RenderMathOptions): void;
}
