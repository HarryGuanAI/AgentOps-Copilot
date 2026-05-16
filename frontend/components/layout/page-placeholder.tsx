type PagePlaceholderProps = {
  title: string;
  description: string;
};

export function PagePlaceholder({ title, description }: PagePlaceholderProps) {
  return (
    <section>
      <div className="mb-6">
        <h1 className="text-2xl font-semibold tracking-normal">{title}</h1>
        <p className="mt-2 text-sm text-muted">{description}</p>
      </div>
      <div className="rounded-lg border border-line bg-white p-6 shadow-soft">
        <p className="text-sm text-muted">Phase 0 已创建页面入口，后续切片会补充真实 API 和交互。</p>
      </div>
    </section>
  );
}

