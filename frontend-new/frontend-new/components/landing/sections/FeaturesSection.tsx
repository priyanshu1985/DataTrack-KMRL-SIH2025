import { 
  ScanText, 
  FileSearch, 
  GitBranch, 
  Bell, 
  Search 
} from "lucide-react"

const features = [
  {
    icon: ScanText,
    title: "Automated OCR",
    description:
      "Extract text from scanned documents with support for both English and Malayalam languages.",
    tag: "AI-Powered",
  },
  {
    icon: FileSearch,
    title: "AI-Generated Summaries",
    description:
      "Get instant summaries and key insights from lengthy documents and reports.",
    tag: "Smart Processing",
  },
  {
    icon: GitBranch,
    title: "Auto-Routing",
    description:
      "Automatically route documents to relevant departments based on content classification.",
    tag: "Workflow",
  },
  {
    icon: Bell,
    title: "Compliance Alerts",
    description:
      "Receive timely notifications for regulatory updates and compliance deadlines.",
    tag: "Compliance",
  },
  {
    icon: Search,
    title: "Centralized Search",
    description:
      "Search across all documents with advanced filters for quick information retrieval.",
    tag: "Discovery",
  },
]

const FeaturesSection = () => {
  return (
    <section id="features" className="section-padding bg-background">
      <div className="section-container">
        <div className="max-w-3xl mb-10">
          <h2 className="text-2xl md:text-3xl font-semibold text-foreground mb-3">
            What DataTrack Does
          </h2>
          <p className="text-muted-foreground">
            A comprehensive suite of tools designed for efficient document 
            management in government operations.
          </p>
        </div>

        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
          {features.map((feature, index) => (
            <div
              key={index}
              className="govt-card group hover:border-primary/40 transition-colors animate-fade-in"
              style={{ animationDelay: `${index * 80}ms` }}
            >
              <div className="flex items-start justify-between mb-4">
                <div className="flex items-center justify-center w-12 h-12 bg-secondary/10 rounded group-hover:bg-secondary/20 transition-colors">
                  <feature.icon className="w-6 h-6 text-secondary" />
                </div>
                <span className="text-xs font-medium text-muted-foreground bg-muted border border-border px-2 py-1 rounded">
                  {feature.tag}
                </span>
              </div>
              <h3 className="text-lg font-medium text-foreground mb-2">
                {feature.title}
              </h3>
              <p className="text-sm text-muted-foreground leading-relaxed">
                {feature.description}
              </p>
            </div>
          ))}
        </div>
      </div>
    </section>
  )
}

export default FeaturesSection
