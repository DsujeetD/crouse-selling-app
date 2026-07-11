import { Sparkles } from "lucide-react";

export const BrandMark = ({ compact = false }) => (
  <div className="brand-mark" data-testid="brand-mark">
    <span className="brand-icon" data-testid="brand-icon"><Sparkles size={16} strokeWidth={2.4} /></span>
    {!compact && <span data-testid="brand-name">FORGE<span className="brand-dot">/AI</span></span>}
  </div>
);