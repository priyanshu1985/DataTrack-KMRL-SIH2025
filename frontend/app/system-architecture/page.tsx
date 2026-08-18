import { Button } from "@/components/ui/button"
import Link from "next/link"
import { ArrowLeft } from "lucide-react"

export default function SystemArchitecturePage() {
  return (
    <div className="min-h-screen bg-background">
      <div className="section-container py-16">
        <div className="mb-8">
          <Button variant="outline" asChild>
            <Link href="/landing">
              <ArrowLeft className="w-4 h-4 mr-2" />
              Back to Landing
            </Link>
          </Button>
        </div>
        
        <div className="max-w-4xl">
          <h1 className="text-4xl font-bold mb-6">System Architecture</h1>
          
          <div className="prose max-w-none">
            <h2>DataTrack - KMRL Document Management System</h2>
            
            <h3>Overview</h3>
            <p>
              DataTrack is an intelligent document automation system designed specifically for 
              Kochi Metro Rail Limited (KMRL) to streamline document processing, compliance tracking, 
              and departmental routing.
            </p>
            
            <h3>Key Components</h3>
            <ul>
              <li><strong>Frontend:</strong> Next.js with TypeScript, Tailwind CSS</li>
              <li><strong>Backend:</strong> FastAPI with Python</li>
              <li><strong>Database:</strong> PostgreSQL with Supabase</li>
              <li><strong>Storage:</strong> AWS S3 for document storage</li>
              <li><strong>AI Services:</strong> Google Vision API, Gemini AI</li>
              <li><strong>Authentication:</strong> Supabase Auth with RBAC</li>
            </ul>
            
            <h3>Features</h3>
            <ul>
              <li>AI-powered OCR and document classification</li>
              <li>Multilingual support (English/Malayalam)</li>
              <li>Role-based access control</li>
              <li>Real-time notifications</li>
              <li>Document search and analytics</li>
              <li>Compliance tracking and reporting</li>
            </ul>
            
            <div className="mt-8">
              <Button asChild>
                <Link href="/login">
                  Access System Portal
                </Link>
              </Button>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}