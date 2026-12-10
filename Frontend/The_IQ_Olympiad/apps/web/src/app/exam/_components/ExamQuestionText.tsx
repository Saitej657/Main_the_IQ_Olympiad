"use client";

import React, { useMemo } from "react";
import { ExamMathText } from "./ExamMathText";

type TextBlock =
  | { type: "text"; value: string }
  | { type: "table"; headers: string[]; rows: string[][] };

function splitCells(line: string): string[] {
  const trimmed = line.trim().replace(/^\|/, "").replace(/\|$/, "");
  return trimmed.split("|").map((cell) => cell.trim());
}

function isSeparatorRow(cells: string[]): boolean {
  if (cells.length === 0) return false;
  return cells.every((cell) => /^:?-{3,}:?$/.test(cell.replace(/\s/g, "")));
}

/**
 * Peel leading prose before a markdown table, e.g.
 * `The table below...: | Check-in | ...` → intro text + table row.
 */
function splitLeadingTextAndTable(line: string): {
  leadingText: string;
  tablePart: string;
} {
  const idx = line.indexOf("|");
  if (idx <= 0) {
    return { leadingText: "", tablePart: line };
  }
  const leadingText = line.slice(0, idx).trim();
  const tablePart = line.slice(idx).trim();
  if (leadingText && tablePart.includes("|")) {
    return { leadingText, tablePart };
  }
  return { leadingText: "", tablePart: line };
}

/**
 * Peel trailing prose after a closed markdown row, e.g.
 * `| D | 8 | 270 | Based on the table...` → table row + leftover text.
 */
function splitTableLineAndTrailingText(line: string): {
  tableLine: string;
  trailingText: string;
} {
  const match = line.match(/^(\|.+\|)\s*(.*)$/);
  if (!match) {
    return { tableLine: line, trailingText: "" };
  }
  const tableLine = match[1] ?? line;
  const trailingText = (match[2] ?? "").trim();
  if (!trailingText) {
    return { tableLine, trailingText: "" };
  }
  // Trailing segment still looks like table cells — keep it on the line.
  if (trailingText.includes("|")) {
    return { tableLine: line, trailingText: "" };
  }
  return { tableLine, trailingText };
}

/**
 * AI questions often embed GFM tables on one line:
 * "...: | H1 | H2 | | :---: | :---: | | A | 1 |"
 * Turn those into real newlines between rows.
 */
export function normalizeEmbeddedMarkdownTables(text: string): string {
  if (!text.includes("|")) {
    return text;
  }

  const hasSeparator = /\|?\s*:?-{3,}:?\s*\|/.test(text);
  if (!hasSeparator) {
    return text;
  }

  // Between two rows the stream looks like: "| | nextcell"
  // (closing pipe of previous row + opening pipe of next row).
  return text.replace(/\|\s*\|/g, "|\n|");
}

function parseQuestionBlocks(raw: string): TextBlock[] {
  const text = normalizeEmbeddedMarkdownTables(raw);
  const lines = text.split(/\r?\n/);
  const blocks: TextBlock[] = [];
  let textBuffer: string[] = [];

  const flushText = () => {
    const value = textBuffer.join("\n").trim();
    if (value) {
      blocks.push({ type: "text", value });
    }
    textBuffer = [];
  };

  let i = 0;
  while (i < lines.length) {
    const line = lines[i] ?? "";
    const looksLikeTable = line.includes("|") && splitCells(line).length >= 2;

    if (!looksLikeTable) {
      textBuffer.push(line);
      i += 1;
      continue;
    }

    const tableLines: string[] = [];
    const trailingAfterTable: string[] = [];
    while (i < lines.length) {
      let candidate = lines[i] ?? "";
      if (!candidate.includes("|") || splitCells(candidate).length < 2) {
        break;
      }

      if (tableLines.length === 0) {
        const { leadingText, tablePart } = splitLeadingTextAndTable(candidate);
        if (leadingText) {
          textBuffer.push(leadingText);
        }
        candidate = tablePart;
      }

      if (!candidate.includes("|") || splitCells(candidate).length < 2) {
        break;
      }

      const { tableLine, trailingText } = splitTableLineAndTrailingText(candidate);
      tableLines.push(tableLine);
      i += 1;
      if (trailingText) {
        trailingAfterTable.push(trailingText);
        break;
      }
    }

    const parsedRows = tableLines.map(splitCells).filter((row) => row.length > 0);
    if (parsedRows.length < 2) {
      textBuffer.push(...tableLines, ...trailingAfterTable);
      continue;
    }

    const separatorIndex = parsedRows.findIndex(isSeparatorRow);
    let headers: string[];
    let body: string[][];

    if (separatorIndex === 1) {
      headers = parsedRows[0] ?? [];
      body = parsedRows.slice(2);
    } else if (separatorIndex === 0) {
      headers = parsedRows[1] ?? [];
      body = parsedRows.slice(2);
    } else {
      headers = parsedRows[0] ?? [];
      body = parsedRows.slice(1);
    }

    const width = Math.max(
      headers.length,
      ...body.map((row) => row.length),
      0,
    );
    if (width < 2 || body.length === 0) {
      textBuffer.push(...tableLines, ...trailingAfterTable);
      continue;
    }

    flushText();
    blocks.push({
      type: "table",
      headers: Array.from({ length: width }, (_, idx) => headers[idx] ?? ""),
      rows: body.map((row) =>
        Array.from({ length: width }, (_, idx) => row[idx] ?? ""),
      ),
    });
    if (trailingAfterTable.length > 0) {
      textBuffer.push(...trailingAfterTable);
    }
  }

  flushText();
  return blocks;
}

type ExamQuestionTextProps = {
  text: string;
  className?: string;
};

export const ExamQuestionText = React.memo(function ExamQuestionText({
  text,
  className = "",
}: ExamQuestionTextProps) {
  const blocks = useMemo(() => parseQuestionBlocks(text || ""), [text]);

  return (
    <div
      className={`space-y-3 text-[13px] sm:text-sm font-semibold text-slate-900 leading-relaxed break-words [overflow-wrap:anywhere] ${className}`}
    >
      {blocks.map((block, index) => {
        if (block.type === "text") {
          return (
            <ExamMathText
              key={`text-${index}`}
              as="p"
              text={block.value}
              className="whitespace-pre-wrap break-words [overflow-wrap:anywhere]"
            />
          );
        }

        return (
          <div
            key={`table-${index}`}
            className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-xs"
          >
            <table className="min-w-full border-collapse text-left text-[12px] sm:text-sm">
              <thead className="bg-slate-50">
                <tr>
                  {block.headers.map((header, headerIndex) => (
                    <th
                      key={`h-${headerIndex}`}
                      className="border-b border-slate-200 px-3 py-2 font-black text-slate-700 whitespace-nowrap"
                    >
                      <ExamMathText text={header} />
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {block.rows.map((row, rowIndex) => (
                  <tr
                    key={`r-${rowIndex}`}
                    className={rowIndex % 2 === 0 ? "bg-white" : "bg-slate-50/70"}
                  >
                    {row.map((cell, cellIndex) => (
                      <td
                        key={`c-${rowIndex}-${cellIndex}`}
                        className="border-b border-slate-100 px-3 py-2 font-semibold text-slate-800 whitespace-nowrap"
                      >
                        <ExamMathText text={cell} />
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        );
      })}
    </div>
  );
});
