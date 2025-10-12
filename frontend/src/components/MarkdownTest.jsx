// Test component to debug markdown rendering
import React from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { formatAuditText } from '../utils/textFormatter';

const MarkdownTest = () => {
  const testText = `**Identified Root Cause:** Inadequate Species Homology Modeling. Reliance on *Canis familiaris* (Beagle) model which exhibited an R-17 hepatic clearance pathway (CYP2E1 dominance) not predictive of human metabolic clearance (CYP3A4/CYP2D6 poly-dominance).

**Impact on Trial T401:** The observed toxicity threshold (Cmax) in Cohort C was lower than the maximum non-toxic Cmax established in the Pre-Clinical Data Package (PDP).

**Citation:**
* **Document Name:** 2. Root Cause Analysis (RCA) – Trial T401 Termination.xlsx
* **Section:** RCA Category A. Pre-Clinical Translation

**Confidence Assessment:** High. The information is directly and explicitly stated in the provided document under the requested category.`;

  return (
    <div className="p-6 max-w-4xl mx-auto">
      <h2 className="text-xl font-bold mb-4">Markdown Rendering Test</h2>
      
      <div className="mb-6">
        <h3 className="text-lg font-semibold mb-2">Raw Text:</h3>
        <pre className="bg-gray-100 p-4 rounded text-sm overflow-x-auto whitespace-pre-wrap">
          {testText}
        </pre>
      </div>

      <div className="mb-6">
        <h3 className="text-lg font-semibold mb-2">Formatted Text:</h3>
        <pre className="bg-gray-100 p-4 rounded text-sm overflow-x-auto whitespace-pre-wrap">
          {formatAuditText(testText)}
        </pre>
      </div>

      <div className="mb-6">
        <h3 className="text-lg font-semibold mb-2">Rendered Markdown:</h3>
        <div className="border border-gray-300 p-4 rounded bg-white">
          <div className="prose prose-sm max-w-none prose-p:my-2 prose-headings:my-3 prose-ul:my-2 prose-ol:my-2 prose-li:my-1 prose-strong:font-bold prose-em:italic">
            <ReactMarkdown 
              remarkPlugins={[remarkGfm]}
              components={{
                h1: ({children}) => <h1 className="text-xl font-bold text-gray-900 mt-4 mb-2">{children}</h1>,
                h2: ({children}) => <h2 className="text-lg font-semibold text-gray-900 mt-3 mb-2">{children}</h2>,
                h3: ({children}) => <h3 className="text-base font-semibold text-gray-800 mt-3 mb-1">{children}</h3>,
                h4: ({children}) => <h4 className="text-sm font-medium text-gray-800 mt-2 mb-1">{children}</h4>,
                strong: ({children}) => <strong className="font-bold text-gray-900">{children}</strong>,
                em: ({children}) => <em className="italic text-gray-800">{children}</em>,
                ul: ({children}) => <ul className="list-disc list-inside space-y-1 my-2">{children}</ul>,
                ol: ({children}) => <ol className="list-decimal list-inside space-y-1 my-2">{children}</ol>,
                li: ({children}) => <li className="text-gray-800 leading-relaxed">{children}</li>,
                p: ({children}) => <p className="text-gray-800 leading-relaxed my-2">{children}</p>,
                blockquote: ({children}) => <blockquote className="border-l-4 border-blue-200 pl-4 italic text-gray-700 my-2">{children}</blockquote>,
                code: ({inline, children}) => 
                  inline ? 
                    <code className="bg-gray-100 px-1 py-0.5 rounded text-sm font-mono text-gray-800">{children}</code> :
                    <code className="block bg-gray-100 p-2 rounded text-sm font-mono text-gray-800 overflow-x-auto">{children}</code>
              }}
            >
              {formatAuditText(testText)}
            </ReactMarkdown>
          </div>
        </div>
      </div>
    </div>
  );
};

export default MarkdownTest;