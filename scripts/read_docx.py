#!/usr/bin/env python
"""Extract docx content."""
import docx

doc = docx.Document('marey_architecture.docx')
for i, para in enumerate(doc.paragraphs):
    text = para.text.strip()
    if text:
        print(f"{i+1}. {text}")