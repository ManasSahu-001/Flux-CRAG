export default function EmptyState({ text }) {
  return (
    <div className="grid min-h-40 place-items-center rounded-lg border border-dashed border-slate-200 bg-slate-50/50 px-6 py-10 text-center">
      <p className="max-w-xs text-xs leading-relaxed text-slate-500">{text}</p>
    </div>
  );
}
