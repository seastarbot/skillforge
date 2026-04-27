# PDF Parser Skill

Parse PDF documents and extract structured content using MinerU.

## When to Use

Use this skill when you need to extract text, tables, and images from PDF files.

## Instructions

1. Use the MinerU CLI to parse PDFs
2. Output is clean Markdown format
3. Supports OCR for scanned documents

## Examples

```bash
# Parse a PDF to Markdown
mineru document.pdf -o output/

# Parse with OCR
mineru scanned.pdf --ocr -o output/
```

```python
import subprocess

result = subprocess.run(
    ["mineru", "document.pdf", "-o", "output/"],
    capture_output=True, text=True
)
print(result.stdout)
```

## Constraints

- Requires MinerU installed (`pip install mineru`)
- Large PDFs (>100 pages) may take several minutes
