import { 
  Zap, 
  Users, 
  ShieldCheck, 
  BookOpen 
} from "lucide-react"

const benefits = [
  {
    icon: Zap,
    title: "Faster Decisions",
    description:
      "Reduce document processing time by up to 80% with automated workflows and instant access to information.",
    metric: "80% Faster",
  },
  {
    icon: Users,
    title: "Reduced Manual Work",
    description:
      "Free up staff time from repetitive document handling tasks to focus on strategic initiatives.",
    metric: "60% Less Manual Tasks",
  },
  {
    icon: ShieldCheck,
    title: "Zero Missed Compliance",
    description:
      "Automated tracking ensures all regulatory requirements and deadlines are met without fail.",
    metric: "100% Compliance Rate",
  },
  {
    icon: BookOpen,
    title: "Preserved Knowledge",
    description:
      "Centralized repository captures institutional knowledge, ensuring continuity across personnel changes.",
    metric: "Complete Archive",
  },
]

const BenefitsSection = () => {
  return (
    <section className="section-padding bg-background">
      <div className="section-container">
        <div className="max-w-3xl mb-10">
          <h2 className="text-2xl md:text-3xl font-semibold text-foreground mb-3">
            Key Benefits for KMRL
          </h2>
          <p className="text-muted-foreground">
            Tangible improvements in operational efficiency and governance outcomes.
          </p>
        </div>

        <div className="grid md:grid-cols-2 gap-6">
          {benefits.map((benefit, index) => (
            <div
              key={index}
              className="govt-card flex gap-5 animate-fade-in"
              style={{ animationDelay: `${index * 100}ms` }}
            >
              <div className="flex items-center justify-center w-14 h-14 bg-secondary text-secondary-foreground rounded shrink-0">
                <benefit.icon className="w-7 h-7" />
              </div>
              <div className="flex-1">
                <div className="flex items-start justify-between gap-4 mb-2">
                  <h3 className="text-lg font-medium text-foreground">
                    {benefit.title}
                  </h3>
                  <span className="text-xs font-medium text-secondary bg-secondary/10 border border-secondary/20 px-2 py-1 rounded shrink-0">
                    {benefit.metric}
                  </span>
                </div>
                <p className="text-sm text-muted-foreground leading-relaxed">
                  {benefit.description}
                </p>
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  )
}

export default BenefitsSection
