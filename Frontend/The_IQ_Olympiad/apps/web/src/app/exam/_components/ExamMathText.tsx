"use client";

import React, { useMemo } from "react";
import katex from "katex";
import "katex/dist/katex.min.css";

type Segment =
  | { type: "text"; value: string }
  | { type: "math"; value: string; display: boolean };

/**
 * AI stems often ship escaped TeX: `\$f(n)\$`, `\{`, `\lfloor` without math mode.
 * Normalize so KaTeX (and unicode fallbacks) can render cleanly.
 */
export function normalizeExamMathSource(raw: string): string {
  if (!raw) return "";

  let text = raw
    // Common double-escaped backslashes
    .replace(/\\\\(?=[a-zA-Z{])/g, "\\");

  return text;
}

const PLAIN_LATEX_TO_UNICODE: Array<[RegExp, string]> = [
  [/\\lfloor/g, "⌊"],
  [/\\rfloor/g, "⌋"],
  [/\\lceil/g, "⌈"],
  [/\\rceil/g, "⌉"],
  [/\\ldots/g, "…"],
  [/\\dots/g, "…"],
  [/\\cdots/g, "⋯"],
  [/\\times/g, "×"],
  [/\\div/g, "÷"],
  [/\\leq/g, "≤"],
  [/\\le(?![a-zA-Z])/g, "≤"],
  [/\\geq/g, "≥"],
  [/\\ge(?![a-zA-Z])/g, "≥"],
  [/\\neq/g, "≠"],
  [/\\ne(?![a-zA-Z])/g, "≠"],
  [/\\approx/g, "≈"],
  [/\\pm/g, "±"],
  [/\\mp/g, "∓"],
  [/\\cdot/g, "·"],
  [/\\bullet/g, "•"],
  [/\\infty/g, "∞"],
  [/\\rightarrow/g, "→"],
  [/\\leftarrow/g, "←"],
  [/\\Rightarrow/g, "⇒"],
  [/\\Leftrightarrow/g, "⇔"],
  [/\\in(?![a-zA-Z])/g, "∈"],
  [/\\notin/g, "∉"],
  [/\\subset/g, "⊂"],
  [/\\subseteq/g, "⊆"],
  [/\\cup/g, "∪"],
  [/\\cap/g, "∩"],
  [/\\emptyset/g, "∅"],
  [/\\%/g, "%"],
  [/\\#/g, "#"],
  [/\\&/g, "&"],
  [/\\_/g, "_"],
  [/\\\{/g, "{"],
  [/\\\}/g, "}"],
];

function plainLatexToUnicode(text: string): string {
  let out = text;
  for (const [pattern, replacement] of PLAIN_LATEX_TO_UNICODE) {
    out = out.replace(pattern, replacement);
  }
  // \frac{a}{b} → (a)/(b) when outside KaTeX
  out = out.replace(/\\frac\{([^{}]+)\}\{([^{}]+)\}/g, "($1)/($2)");
  // Strip remaining simple one-arg commands like \mathrm{n} → n
  out = out.replace(/\\[a-zA-Z]+\{([^{}]*)\}/g, "$1");
  return out;
}

function isLikelyMath(inner: string): boolean {
  const trimmed = inner.trim();
  if (!trimmed) return false;
  // If it has LaTeX commands or standard math symbols, it is likely math
  if (/\\[a-zA-Z]+/.test(trimmed)) return true;
  if (/[\^_{}=+<>/*\-]/.test(trimmed)) return true;
  // If it contains common English words and spaces, it is natural text, not math
  if (
    /\b(each|and|cost|costs|costing|the|of|in|to|for|with|per|items?|notebooks?|pens?|plan|plans|which|what|under|these)\b/i.test(
      trimmed
    )
  ) {
    return false;
  }
  // If it contains multiple words with spaces and only letters/digits, not math
  if (trimmed.includes(" ") && !/[+=\-*/^_<>\\]/.test(trimmed)) {
    return false;
  }
  return true;
}

function splitMathSegments(source: string): Segment[] {
  const normalized = normalizeExamMathSource(source);
  const segments: Segment[] = [];
  
  // 1. $$ ... $$ (display math)
  // 2. \[ ... \] (display math)
  // 3. \( ... \) (inline math)
  // 4. $ ... $ (inline math with strict boundary and non-currency checks)
  const pattern =
    /\$\$([\s\S]+?)\$\$|\\\[([\s\S]+?)\\\]|\\\(([\s\S]+?)\\\)|(?<![\w\\$])\$(?!\s)([^$\n]+?)(?<!\s)\$(?![\w$])/g;

  let last = 0;
  let match: RegExpExecArray | null;

  while ((match = pattern.exec(normalized)) !== null) {
    const fullMatch = match[0];
    const displayDoubleDollar = match[1];
    const displayBracket = match[2];
    const inlineParen = match[3];
    const inlineDollar = match[4];

    // For inline dollar, verify it is likely math and not text/currency
    if (inlineDollar != null && !isLikelyMath(inlineDollar)) {
      continue;
    }

    if (match.index > last) {
      segments.push({
        type: "text",
        value: plainLatexToUnicode(normalized.slice(last, match.index)),
      });
    }

    if (displayDoubleDollar != null) {
      segments.push({ type: "math", value: displayDoubleDollar, display: true });
    } else if (displayBracket != null) {
      segments.push({ type: "math", value: displayBracket, display: true });
    } else if (inlineParen != null) {
      segments.push({ type: "math", value: inlineParen, display: false });
    } else if (inlineDollar != null) {
      segments.push({ type: "math", value: inlineDollar, display: false });
    }

    last = match.index + fullMatch.length;
  }

  if (last < normalized.length) {
    segments.push({
      type: "text",
      value: plainLatexToUnicode(normalized.slice(last)),
    });
  }

  if (segments.length === 0) {
    segments.push({ type: "text", value: plainLatexToUnicode(normalized) });
  }

  return segments;
}

function renderKatex(tex: string, display: boolean): string {
  try {
    return katex.renderToString(tex, {
      throwOnError: false,
      displayMode: display,
      strict: "ignore",
      trust: false,
    });
  } catch {
    return plainLatexToUnicode(tex);
  }
}

type ExamMathTextProps = {
  text: string;
  className?: string;
  as?: "span" | "div" | "p";
};

export const ExamMathText = React.memo(function ExamMathText({
  text,
  className = "",
  as: Tag = "span",
}: ExamMathTextProps) {
  const renderedSegments = useMemo(() => {
    const segments = splitMathSegments(text || "");
    return segments.map((segment) => {
      if (segment.type === "text") {
        return { type: "text" as const, value: segment.value };
      }
      return {
        type: "math" as const,
        display: segment.display,
        html: renderKatex(segment.value, segment.display),
      };
    });
  }, [text]);

  return (
    <Tag className={className}>
      {renderedSegments.map((segment, index) => {
        if (segment.type === "text") {
          return <React.Fragment key={index}>{segment.value}</React.Fragment>;
        }

        return (
          <span
            key={index}
            className={
              segment.display
                ? "my-2 block overflow-x-auto text-center [&_.katex]:text-[1.05em]"
                : "inline [&_.katex]:text-[1em]"
            }
            dangerouslySetInnerHTML={{ __html: segment.html }}
          />
        );
      })}
    </Tag>
  );
});
