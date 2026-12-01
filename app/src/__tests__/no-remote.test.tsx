// The smoke test mocks fetch, so it cannot see a <link> or <script> in a page.
// (Google Fonts was once loaded that way.) This reads the pages themselves.
import { expect, it } from "vitest";

const pages = import.meta.glob(["../../index.html", "../../quick.html", "../../public/mark.html"], {
  query: "?raw", import: "default", eager: true,
}) as Record<string, string>;

it("no page loads anything from another host", () => {
  expect(Object.keys(pages)).toHaveLength(3);
  for (const [name, html] of Object.entries(pages)) {
    expect(html.match(/(?:src|href)\s*=\s*["'](?:https?:)?\/\/|url\(\s*["']?(?:https?:)?\/\//g), name).toBeNull();
  }
});
