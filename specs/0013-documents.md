# 0013. Documents in the chat

Status: draft

## Problem

Someone drops a contract in PDF or an essay in Word into the chat and asks what it says. Efia answers that only pictures and video can be attached. Even a plain text file is refused.

## Behaviour

- PDF, Word (`.docx`) and text files (`.txt`, `.md`, `.csv`, code and others) are attached like pictures: dropped, pasted or with **+**. The chip shows the name and the number of pages, for Word and text the size.
- The text is taken out on this computer. A local model sends it nowhere; a model by API gets it together with the question.
- A document that fits is given to the model whole. A longer one is given from the beginning, up to half of the context, and the message says so: “pages 1–24 of 180 read”. The model reads further pages or searches the document by itself when the question needs it, and that is shown as a step.
- The model is told the page numbers, so it can name the page it took something from.
- Scanned pages have no text. They go as pictures, up to 16 of them, to a model that sees. If the chosen model does not see, Efia says so before sending and offers another, as with pictures.
- The document stays with its chat: the next questions can be about it, and it is deleted together with the chat or with its message.
- A file with a password, a damaged one, an empty one and one over 100 MB are refused with the reason. The old `.doc` is refused with the advice to save it as `.docx` or PDF.
- Reading does not freeze the window, and the file can be removed while it is read.

## Not included

Excel and PowerPoint. Recognising text in scans without a model that sees. Changing documents. Pictures inside Word files.

## Criteria

- [ ] C1. The text of PDF, Word and text files reaches the model, with page numbers for PDF → check: "a document reaches the model"
- [ ] C2. A long document takes at most half of the context, and the message says how much was read → check: "a long document fits the context"
- [ ] C3. The model can read further and search in the document → check: "the model reads the rest of a document"
- [ ] C4. Scanned pages go as pictures → check: "scanned pages go as pictures"
- [ ] C5. Bad files are refused with a clear reason → check: "a bad document is refused with the reason"
- [ ] C6. The document is deleted with its chat or message → check: "a document is deleted with its chat"
- [ ] C7. Answers about a real contract and a real scan are right → by hand: ask for a fact from the middle of a 100-page PDF and from a scan
- [ ] C8. Installed from scratch, it works on Windows, Mac and Linux → check: "a document reaches the model"

## Plan

Written after the behaviour is agreed. One new package is needed: `pypdfium2`, the PDF engine of Chrome with a free licence, ready-made for all three systems. It reads text and draws scanned pages. Word files are read without a package.

## Tasks

- [ ] T1. Reading files and refusing bad ones (C1, C5, C8)
- [ ] T2. Fitting the context, reading further, search (C2, C3)
- [ ] T3. Scans (C4)
- [ ] T4. Attaching, chips, deleting (C6)
- [ ] T5. Try with a real model, guide, README, website (C7)
