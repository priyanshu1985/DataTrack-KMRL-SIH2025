import { AlertTriangle, Clock, FileWarning, Database } from "lucide-react"

const challenges = [
  {
    icon: Database,
    title: "Information Overload",
    description:
      "Critical documents scattered across departments, making retrieval time-consuming and error-prone.",
  },
  {
    icon: Clock,
    title: "Delayed Decisions",
    description:
      "Manual routing and processing creates bottlenecks, slowing down time-sensitive approvals.",
  },
  {
    icon: FileWarning,
    title: "Compliance Risk",
    description:
      "Tracking regulatory updates and ensuring compliance across documents is increasingly complex.",
  },
  {
    icon: AlertTriangle,
    title: "Knowledge Loss",
    description:
      "Institutional knowledge leaves with personnel, creating gaps in organizational memory.",
  },
]

const ChallengeSection = () => {
  return (
    <section id="overview" className="section-padding section-alt">
      <div className="section-container">
        <div className="max-w-3xl mb-10">
          <h2 className="text-2xl md:text-3xl font-semibold text-foreground mb-3">
            The Challenge
          </h2>
          <p className="text-muted-foreground">
            Government organizations face unique document management challenges 
            that impact efficiency and compliance.
          </p>
        </div>

        <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6">
          {challenges.map((challenge, index) => (
            <div
              key={index}
              className="govt-card animate-fade-in"
              style={{ animationDelay: `${index * 100}ms` }}
            >
              <div className="flex items-center justify-center w-12 h-12 bg-primary/10 rounded mb-4">
                <challenge.icon className="w-6 h-6 text-primary" />
              </div>
              <h3 className="text-lg font-medium text-foreground mb-2">
                {challenge.title}
              </h3>
              <p className="text-sm text-muted-foreground leading-relaxed">
                {challenge.description}
              </p>
            </div>
          ))}
        </div>
      </div>
    </section>
  )
}

export default ChallengeSection
