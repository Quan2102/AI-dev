import type { MessageKey } from "./vi";

export const en: Record<MessageKey, string> = {
  "app.name": "StudyFlow AI",
  "app.demo": "Demo: accounts and AI are simulated. Do not upload private documents.",
  "app.skip": "Skip to main content",

  "landing.title": "Learn from your own documents, with a source behind every answer",
  "landing.lead":
    "Upload a lecture, ask questions, take a short quiz. StudyFlow points to the topics you are weak on and the passage to read again.",
  "landing.start": "Create account",
  "landing.login": "Sign in",
  "landing.example": "An example answer. Select a bracketed number to see its source.",
  "landing.q": "Why is RSA secure?",
  "landing.a":
    "RSA's security rests on how hard it is to factor a large integer into two primes [1]. The public key contains n and e, while the private key d stays secret [2].",
  "landing.doc": "Cryptography lecture",
  "landing.quote1": "Factoring n = p × q is believed to be hard when p and q are large enough.",
  "landing.quote2": "The public key is the pair (n, e). Only the recipient knows the private key d.",
  "landing.stepsTitle": "One study loop",
  "landing.step1": "Upload a document",
  "landing.step1Text": "PDF with a text layer, DOCX or TXT, up to 5 MB.",
  "landing.step2": "Ask and summarize",
  "landing.step2Text": "Each point links to its page or section. If the document does not say, StudyFlow says so.",
  "landing.step3": "Test yourself",
  "landing.step3Text": "5 to 10 questions on a topic, with explanations and sources after you submit.",
  "landing.step4": "Review what is weak",
  "landing.step4Text": "Topic scores are a rough guide based on the questions you have answered.",
  "landing.limits": "Academic pilot. Use public or non-sensitive documents only.",

  "source.heading": "Sources",
  "source.number": "Source {number}",
  "source.page": "page {page}",
  "source.pages": "pages {start}–{end}",
  "source.section": "section {section}",

  "notFound.title": "This page does not exist",
  "notFound.text": "The link may be old or mistyped.",
  "notFound.home": "Go to the home page",
};
