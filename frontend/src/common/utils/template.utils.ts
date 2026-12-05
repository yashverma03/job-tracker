const PLACEHOLDER_PATTERN = /\{\{([^{}]+)\}\}/g;

export type TemplateValues = Record<string, string | number>;

/** Replaces every `{{name}}` in `template` with `values[name]`, inserted literally. */
export function renderTemplate(template: string, values: TemplateValues): string {
  return template.replace(PLACEHOLDER_PATTERN, (_match, key: string) => {
    if (!Object.hasOwn(values, key)) {
      throw new Error(`Unknown placeholder {{${key}}} in "${template}"`);
    }
    return String(values[key]);
  });
}

export function renderLines(lines: string[], values: TemplateValues): string {
  return lines.map((line) => renderTemplate(line, values)).join('\n');
}
