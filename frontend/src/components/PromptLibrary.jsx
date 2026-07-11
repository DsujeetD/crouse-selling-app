import { ArrowUpRight } from "lucide-react";
import { promptGroups } from "../data/prompts";

export const PromptLibrary = ({ onSelect, compact = false }) => (
  <section className={compact ? "prompt-library compact" : "prompt-library"} data-testid="prompt-library">
    <div className="section-kicker" data-testid="prompt-library-title">30 STARTING POINTS</div>
    <div className="prompt-groups">
      {promptGroups.map((group) => (
        <div className="prompt-group" key={group.id} data-testid={`prompt-group-${group.id}`}>
          <h3 data-testid={`prompt-group-title-${group.id}`}>{group.label}</h3>
          <div className="prompt-grid">
            {group.prompts.map((prompt, index) => (
              <button key={prompt} className="prompt-card" onClick={() => onSelect(prompt)} data-testid={`prompt-${group.id}-${index}`}>
                <span>{prompt}</span><ArrowUpRight size={15} />
              </button>
            ))}
          </div>
        </div>
      ))}
    </div>
  </section>
);