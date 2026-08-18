"use client";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Textarea } from "@/components/ui/textarea";
import { useToast } from "@/hooks/use-toast";
import { documentUploadService } from "@/lib/upload-service";
import { useLanguage } from "@/contexts/language-context";
import {
  AlertCircle,
  AlertTriangle,
  Building2,
  Calendar,
  CheckCircle,
  ChevronDown,
  ChevronUp,
  Clock,
  Copy,
  Edit,
  File,
  FileSpreadsheet,
  FileText,
  Image,
  IndianRupee,
  Languages,
  Loader2,
  Plus,
  Shield,
  Upload,
  Users,
  X
} from "lucide-react";
import React, { useCallback, useState, useRef } from "react";

interface UploadedFile {
  id: string;
  name: string;
  size: number;
  type: string;
  status: "preparing" | "uploading" | "processing" | "completed" | "error";
  progress: number;
  currentStep: number;
  documentId?: string;
  error?: string;
  ocrResults?: {
    confidence: number;
    language: string;
    extractedText: string;
    translatedText?: string;  // NEW: Translated text if translation occurred
    wasTranslated?: boolean;  // NEW: Flag indicating if translation happened
    detectedLanguage?: string; // NEW: Language detected by translation service
    keyInfo: any;
    classification: string;
    department: string;
    priority: string;
    priorityScore: number;
    qualityIssues: string[];
    entities: Array<{ type: string; value: string; confidence?: number; normalized_value?: string }>;

    // Summary results
    summary?: string;
    keyPoints?: string[];
    actionItems?: Array<{
      action: string;
      assignee?: string;
      deadline?: string;
      priority?: string;
    }>;
    importantDates?: Array<{
      date: string;
      description: string;
    }>;

    // Priority details
    urgencyFactors?: Array<{
      factor: string;
      weight: number;
      evidence?: string;
    }>;
    deadlineDetected?: string;
    actionRequired?: boolean;
    escalationNeeded?: boolean;
    reasoning?: string;
  };
}

const FileProcessingCard = ({ file, onRemove }: { file: UploadedFile; onRemove: (id: string) => void }) => {
  const [showOCRResults, setShowOCRResults] = useState(false);
  const [isEditing, setIsEditing] = useState(false);
  const [editedText, setEditedText] = useState("");

  // Update editedText when ocrResults change
  React.useEffect(() => {
    if (file.ocrResults?.extractedText) {
      setEditedText(file.ocrResults.extractedText);
    }
  }, [file.ocrResults?.extractedText]);
  const FileIcon = getFileIcon(file.type);
  const { toast } = useToast();

  const steps = [
    { name: "Prepare", status: "preparing", estimate: "1s", description: "Preparing file for upload" },
    { name: "Upload", status: "uploading", estimate: "10s", description: "Uploading file to server" },
    { name: "Process", status: "processing", estimate: "30s", description: "Processing document (OCR, classification, extraction)" },
    { name: "Complete", status: "completed", estimate: "", description: "Processing complete" }
  ];

  const getStepIcon = (stepIndex: number) => {
    if (stepIndex < file.currentStep || file.status === "completed") return CheckCircle;
    if (stepIndex === file.currentStep && file.status !== "error") return Loader2;
    if (file.status === "error") return AlertCircle;
    return Clock;
  };

  const getConfidenceBadge = (confidence: number) => {
    if (confidence >= 90) return "default";
    if (confidence >= 70) return "secondary";
    return "destructive";
  };

  const copyToClipboard = (text: string) => {
    navigator.clipboard.writeText(text);
    toast({
      title: "Copied to clipboard",
      description: "Text has been copied successfully.",
    });
  };

  const saveEditedText = () => {
    // In real app, would save to backend
    setIsEditing(false);
    toast({
      title: "Changes saved",
      description: "OCR results have been updated.",
    });
  };

  return (
    <Card className="transition-shadow hover:shadow-md">
      <div className="relative p-3 sm:p-4">
        <Button
          variant="ghost"
          size="sm"
          onClick={() => onRemove(file.id)}
          className="absolute top-2 right-2 h-6 w-6 p-0 opacity-60 hover:opacity-100 z-10"
        >
          <X className="h-3 w-3" />
        </Button>

        <div className="flex items-start gap-3 sm:gap-4 pr-8">
          <div className="w-10 h-10 sm:w-12 sm:h-12 bg-muted rounded-lg flex items-center justify-center flex-shrink-0">
            <FileIcon className="h-5 w-5 sm:h-6 sm:w-6 text-muted-foreground" />
          </div>

          <div className="flex-1 space-y-2 sm:space-y-3 min-w-0">
            <div>
              <p className="text-sm font-medium truncate pr-1">{file.name}</p>
              <p className="text-xs text-muted-foreground">
                {formatFileSize(file.size)} • {file.type.split('/')[1]?.toUpperCase() || 'FILE'}
              </p>
            </div>

            {/* Horizontal Connected Progress */}
            <div className="space-y-3">
              <div className="flex items-center justify-between text-xs">
                <span className="text-muted-foreground">
                  {steps[file.currentStep]?.description || "Processing..."}
                </span>
                {file.status !== "completed" && steps[file.currentStep]?.estimate && (
                  <span className="font-medium text-primary">
                    ~{steps[file.currentStep].estimate} remaining
                  </span>
                )}
              </div>

              <div className="flex items-center justify-between relative">
                {steps.map((step, index) => {
                  const StepIcon = getStepIcon(index);
                  const isActive = index === file.currentStep;
                  const isCompleted = index < file.currentStep || file.status === "completed";
                  const isError = file.status === "error" && index === file.currentStep;

                  return (
                    <div key={step.name} className="flex flex-col items-center relative z-10">
                      <div className={`flex items-center justify-center w-8 h-8 rounded-full border-2 bg-background ${isError ? "border-destructive/30" :
                        isCompleted ? "border-success/30" :
                          isActive ? "border-primary/30" :
                            "bg-muted border-border"
                        }`}>
                        <StepIcon className={`h-4 w-4 ${isError ? "text-destructive" :
                          isCompleted ? "text-success" :
                            isActive ? "text-primary animate-spin" :
                              "text-muted-foreground"
                          }`} />
                      </div>
                      <span className={`text-xs mt-1 font-medium ${isError ? "text-destructive" :
                        isCompleted ? "text-success" :
                          isActive ? "text-primary" :
                            "text-muted-foreground"
                        }`}>
                        {step.name}
                      </span>
                    </div>
                  );
                })}

                {/* Connection lines */}
                <div className="absolute top-4 left-4 right-4 h-0.5 bg-border -z-0">
                  <div
                    className="h-full bg-success transition-all duration-500"
                    style={{ width: `${(file.currentStep / (steps.length - 1)) * 100}%` }}
                  />
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Enhanced OCR Results */}
        {file.ocrResults && (
          <div className="mt-4 pt-4 border-t">
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-2">
                <Badge variant={getConfidenceBadge(file.ocrResults.confidence)}>
                  {file.ocrResults.confidence}% confidence
                </Badge>
                <Badge variant="outline" className="text-xs">
                  {file.ocrResults.language}
                </Badge>
                <Badge
                  variant={
                    file.ocrResults.priority === "HIGH" ? "destructive" :
                      file.ocrResults.priority === "MEDIUM" ? "secondary" :
                        "outline"
                  }
                  className="text-xs"
                >
                  {file.ocrResults.priority} ({file.ocrResults.priorityScore || 0}/10)
                </Badge>
                {file.ocrResults.qualityIssues.length > 0 && (
                  <AlertTriangle className="h-4 w-4 text-warning" />
                )}
              </div>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => setShowOCRResults(!showOCRResults)}
                className="text-primary hover:text-primary/80"
              >
                {showOCRResults ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
                View Results
              </Button>
            </div>

            {showOCRResults && (
              <Card className="border border-primary/20 bg-primary/5">
                <CardContent className="p-4">
                  <Tabs defaultValue="summary" className="space-y-4">
                    <TabsList className="grid w-full grid-cols-6">
                      <TabsTrigger value="summary">Summary</TabsTrigger>
                      <TabsTrigger value="text">Text</TabsTrigger>
                      <TabsTrigger value="entities">Entities</TabsTrigger>
                      <TabsTrigger value="priority">Priority</TabsTrigger>
                      <TabsTrigger value="classification">Category</TabsTrigger>
                      <TabsTrigger value="quality">Quality</TabsTrigger>
                    </TabsList>

                    <TabsContent value="summary" className="space-y-3">
                      <div className="grid grid-cols-2 gap-4">
                        <div className="space-y-2">
                          <Label className="text-xs font-medium text-muted-foreground">CLASSIFICATION</Label>
                          <div className="flex items-center gap-2">
                            <FileText className="h-4 w-4 text-primary" />
                            <span className="font-medium">{file.ocrResults.classification}</span>
                          </div>
                        </div>
                        <div className="space-y-2">
                          <Label className="text-xs font-medium text-muted-foreground">DEPARTMENT</Label>
                          <div className="flex items-center gap-2">
                            <Building2 className="h-4 w-4 text-success" />
                            <span className="font-medium">{file.ocrResults.department}</span>
                          </div>
                        </div>
                      </div>

                      {/* AI-Generated Summary */}
                      {file.ocrResults.summary && (
                        <div className="space-y-2">
                          <Label className="text-xs font-medium text-muted-foreground">EXECUTIVE SUMMARY</Label>
                          <div className="p-3 bg-background rounded border text-sm">
                            {file.ocrResults.summary}
                          </div>
                        </div>
                      )}

                      {/* Key Points */}
                      {file.ocrResults.keyPoints && file.ocrResults.keyPoints.length > 0 && (
                        <div className="space-y-2">
                          <Label className="text-xs font-medium text-muted-foreground">KEY POINTS</Label>
                          <ul className="space-y-1">
                            {file.ocrResults.keyPoints.map((point, idx) => (
                              <li key={idx} className="text-sm flex items-start gap-2">
                                <span className="text-primary mt-1">•</span>
                                <span>{point}</span>
                              </li>
                            ))}
                          </ul>
                        </div>
                      )}

                      {/* Action Items */}
                      {file.ocrResults.actionItems && file.ocrResults.actionItems.length > 0 && (
                        <div className="space-y-2">
                          <Label className="text-xs font-medium text-muted-foreground">ACTION ITEMS</Label>
                          <div className="space-y-2">
                            {file.ocrResults.actionItems.map((item, idx) => (
                              <div key={idx} className="p-2 bg-background rounded border text-sm">
                                <div className="font-medium">{item.action}</div>
                                {(item.assignee || item.deadline) && (
                                  <div className="text-xs text-muted-foreground mt-1 flex gap-3">
                                    {item.assignee && <span>👤 {item.assignee}</span>}
                                    {item.deadline && <span>📅 {item.deadline}</span>}
                                  </div>
                                )}
                              </div>
                            ))}
                          </div>
                        </div>
                      )}

                      {/* Key Information (fallback if no summary) */}
                      {file.ocrResults.keyInfo && Object.keys(file.ocrResults.keyInfo).length > 0 && (
                        <div className="space-y-2">
                          <Label className="text-xs font-medium text-muted-foreground">KEY INFORMATION</Label>
                          <div className="grid gap-2">
                            {Object.entries(file.ocrResults.keyInfo).map(([key, value]: [string, any]) => (
                              <div key={key} className="flex justify-between text-sm py-1 px-2 bg-background rounded border">
                                <span className="font-medium text-muted-foreground">{key}:</span>
                                <span className="text-right">{typeof value === 'string' ? value : JSON.stringify(value)}</span>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                    </TabsContent>

                    <TabsContent value="text" className="space-y-3">
                      {/* Show translation status if applicable */}
                      {file.ocrResults.wasTranslated && (
                        <div className="bg-accent/10 border border-accent/20 rounded-lg p-3 mb-3">
                          <div className="flex items-center gap-2 mb-1">
                            <Languages className="h-4 w-4 text-accent" />
                            <span className="text-sm font-medium text-foreground">
                              Translation Applied
                            </span>
                          </div>
                          <p className="text-xs text-muted-foreground">
                            Original language detected: <strong>{file.ocrResults.detectedLanguage?.toUpperCase() || 'Unknown'}</strong>
                            {' '}&rarr; Translated to <strong>English</strong>
                          </p>
                        </div>
                      )}

                      {/* Original OCR Text */}
                      <div className="space-y-2">
                        <div className="flex items-center justify-between">
                          <Label className="text-xs font-medium text-muted-foreground">
                            {file.ocrResults.wasTranslated ? 'ORIGINAL OCR TEXT' : 'EXTRACTED TEXT'}
                          </Label>
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => copyToClipboard(file.ocrResults!.extractedText)}
                          >
                            <Copy className="h-3 w-3 mr-1" />
                            Copy
                          </Button>
                        </div>
                        <div className="bg-background p-3 rounded text-xs font-mono max-h-40 overflow-y-auto border">
                          {file.ocrResults.extractedText || "No text extracted"}
                        </div>
                        <div className="text-xs text-muted-foreground">
                          {file.ocrResults.extractedText.length} characters • {file.ocrResults.extractedText.split(' ').length} words
                        </div>
                      </div>

                      {/* Translated Text (only show if translation occurred) */}
                      {file.ocrResults.wasTranslated && file.ocrResults.translatedText && (
                        <div className="space-y-2">
                          <div className="flex items-center justify-between">
                            <Label className="text-xs font-medium text-muted-foreground flex items-center gap-1">
                              <Languages className="h-3 w-3" />
                              TRANSLATED TEXT (English)
                            </Label>
                            <Button
                              size="sm"
                              variant="outline"
                              onClick={() => copyToClipboard(file.ocrResults!.translatedText!)}
                            >
                              <Copy className="h-3 w-3 mr-1" />
                              Copy
                            </Button>
                          </div>
                          <div className="bg-primary/5 border border-primary/20 p-3 rounded text-xs font-mono max-h-40 overflow-y-auto">
                            {file.ocrResults.translatedText}
                          </div>
                          <div className="text-xs text-muted-foreground">
                            {file.ocrResults.translatedText.length} characters • {file.ocrResults.translatedText.split(' ').length} words
                          </div>
                        </div>
                      )}

                      {/* Edit functionality */}
                      {!file.ocrResults.wasTranslated && (
                        <div className="flex gap-2">
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => setIsEditing(!isEditing)}
                          >
                            <Edit className="h-3 w-3 mr-1" />
                            {isEditing ? "Cancel" : "Edit Results"}
                          </Button>
                          {isEditing && (
                            <Button size="sm" onClick={saveEditedText}>
                              Save Changes
                            </Button>
                          )}
                        </div>
                      )}
                      {isEditing && !file.ocrResults.wasTranslated && (
                        <Textarea
                          value={editedText}
                          onChange={(e) => setEditedText(e.target.value)}
                          className="min-h-32 font-mono text-xs"
                          placeholder="Enter extracted text here..."
                        />
                      )}
                    </TabsContent>

                    <TabsContent value="entities" className="space-y-3">
                      <div className="space-y-3">
                        <div>
                          <Label className="text-xs font-medium text-muted-foreground mb-2 block">EXTRACTED ENTITIES</Label>
                          <div className="flex flex-wrap gap-2">
                            {file.ocrResults.entities.map((entity, index) => (
                              <Badge key={index} variant="secondary" className="text-xs">
                                <span className="font-medium mr-1">{entity.type}:</span>
                                {entity.value || entity.normalized_value}
                              </Badge>
                            ))}
                          </div>
                        </div>
                        <div>
                          <Label className="text-xs font-medium text-muted-foreground mb-2 block">KEY-VALUE PAIRS</Label>
                          <div className="space-y-1">
                            {file.ocrResults.keyInfo && Object.entries(file.ocrResults.keyInfo).map(([key, value]: [string, any]) => (
                              <div key={key} className="flex justify-between text-sm py-1 px-2 bg-background rounded border">
                                <span className="font-medium text-muted-foreground">{key}:</span>
                                <span className="text-right font-medium">{typeof value === 'string' ? value : JSON.stringify(value)}</span>
                              </div>
                            ))}
                          </div>
                        </div>
                      </div>
                    </TabsContent>

                    <TabsContent value="priority" className="space-y-3">
                      <div className="grid grid-cols-2 gap-4">
                        <div className="p-3 bg-card rounded border">
                          <div className="text-xs text-muted-foreground mb-1">Priority Level</div>
                          <Badge variant={
                            file.ocrResults.priority === "HIGH" ? "destructive" :
                              file.ocrResults.priority === "MEDIUM" ? "secondary" :
                                "outline"
                          } className="text-sm">
                            {file.ocrResults.priority}
                          </Badge>
                        </div>
                        <div className="p-3 bg-card rounded border">
                          <div className="text-xs text-muted-foreground mb-1">Priority Score</div>
                          <div className="text-2xl font-bold">{file.ocrResults.priorityScore || 0}/10</div>
                        </div>
                      </div>

                      {file.ocrResults.reasoning && (
                        <div className="space-y-2">
                          <Label className="text-xs font-medium text-muted-foreground">REASONING</Label>
                          <div className="p-3 bg-background rounded border text-sm">
                            {file.ocrResults.reasoning}
                          </div>
                        </div>
                      )}

                      {file.ocrResults.urgencyFactors && file.ocrResults.urgencyFactors.length > 0 && (
                        <div className="space-y-2">
                          <Label className="text-xs font-medium text-muted-foreground">URGENCY FACTORS</Label>
                          <div className="space-y-2">
                            {file.ocrResults.urgencyFactors.map((factor, idx) => (
                              <div key={idx} className="p-2 bg-background rounded border">
                                <div className="flex justify-between items-start">
                                  <span className="text-sm font-medium">{factor.factor}</span>
                                  <Badge variant="outline" className="text-xs">
                                    {Math.round(factor.weight * 100)}%
                                  </Badge>
                                </div>
                                {factor.evidence && (
                                  <p className="text-xs text-muted-foreground mt-1">{factor.evidence}</p>
                                )}
                              </div>
                            ))}
                          </div>
                        </div>
                      )}

                      {file.ocrResults.deadlineDetected && (
                        <div className="space-y-2">
                          <Label className="text-xs font-medium text-muted-foreground">DETECTED DEADLINE</Label>
                          <div className="p-3 bg-background rounded border text-sm flex items-center gap-2">
                            <Calendar className="h-4 w-4 text-destructive" />
                            <span>{file.ocrResults.deadlineDetected}</span>
                          </div>
                        </div>
                      )}

                      <div className="grid grid-cols-2 gap-2">
                        {file.ocrResults.actionRequired && (
                          <div className="p-2 bg-primary/10 rounded border border-primary/20 text-xs flex items-center gap-2">
                            <AlertCircle className="h-3 w-3 text-primary" />
                            <span>Action Required</span>
                          </div>
                        )}
                        {file.ocrResults.escalationNeeded && (
                          <div className="p-2 bg-destructive/10 rounded border border-destructive/20 text-xs flex items-center gap-2">
                            <AlertTriangle className="h-3 w-3 text-destructive" />
                            <span>Escalation Needed</span>
                          </div>
                        )}
                      </div>
                    </TabsContent>

                    <TabsContent value="classification" className="space-y-3">
                      <div className="grid grid-cols-1 gap-4">
                        <div className="p-3 bg-card rounded border">
                          <div className="flex items-center gap-2 mb-2">
                            <FileText className="h-4 w-4 text-primary" />
                            <span className="font-medium">Document Type</span>
                          </div>
                          <p className="text-sm text-muted-foreground">{file.ocrResults.classification}</p>
                        </div>
                        <div className="p-3 bg-card rounded border">
                          <div className="flex items-center gap-2 mb-2">
                            <Building2 className="h-4 w-4 text-success" />
                            <span className="font-medium">Target Department</span>
                          </div>
                          <p className="text-sm text-muted-foreground">{file.ocrResults.department}</p>
                        </div>
                        <div className="p-3 bg-card rounded border">
                          <div className="flex items-center gap-2 mb-2">
                            <AlertCircle className="h-4 w-4 text-warning" />
                            <span className="font-medium">Priority Level</span>
                          </div>
                          <Badge variant={file.ocrResults.priority === "High" ? "destructive" : file.ocrResults.priority === "Medium" ? "secondary" : "outline"}>
                            {file.ocrResults.priority}
                          </Badge>
                        </div>
                      </div>
                    </TabsContent>

                    <TabsContent value="quality" className="space-y-3">
                      <div className="space-y-3">
                        <div>
                          <Label className="text-xs font-medium text-muted-foreground mb-2 block">OCR QUALITY ASSESSMENT</Label>
                          <div className="flex items-center gap-2 p-2 bg-card rounded border">
                            <div className={`w-2 h-2 rounded-full ${file.ocrResults.confidence >= 90 ? "bg-success" :
                              file.ocrResults.confidence >= 70 ? "bg-warning" : "bg-destructive"
                              }`} />
                            <span className="text-sm">
                              {file.ocrResults.confidence >= 90 ? "High Quality" :
                                file.ocrResults.confidence >= 70 ? "Medium Quality" : "Low Quality - Review Recommended"}
                            </span>
                          </div>
                        </div>

                        {file.ocrResults.qualityIssues.length > 0 ? (
                          <div>
                            <Label className="text-xs font-medium text-muted-foreground mb-2 block">QUALITY ISSUES</Label>
                            <div className="space-y-1">
                              {file.ocrResults.qualityIssues.map((issue, index) => (
                                <div key={index} className="flex items-center gap-2 text-sm text-warning p-2 bg-warning/10 rounded border">
                                  <AlertTriangle className="h-3 w-3 flex-shrink-0" />
                                  {issue}
                                </div>
                              ))}
                            </div>
                          </div>
                        ) : (
                          <div className="flex items-center gap-2 text-sm text-success p-2 bg-success/10 rounded border">
                            <CheckCircle className="h-3 w-3" />
                            No quality issues detected - document ready for processing
                          </div>
                        )}
                      </div>
                    </TabsContent>
                  </Tabs>
                </CardContent>
              </Card>
            )}
          </div>
        )}
      </div>
    </Card>
  );
};

const formatFileSize = (bytes: number) => {
  if (bytes === 0) return "0 Bytes";
  const k = 1024;
  const sizes = ["Bytes", "KB", "MB", "GB"];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + " " + sizes[i];
};

const getFileIcon = (type: string) => {
  if (type.startsWith("image/")) return Image;
  if (type.includes("pdf")) return FileText;
  if (type.includes("spreadsheet") || type.includes("excel")) return FileSpreadsheet;
  if (type.includes("document") || type.includes("word")) return FileText;
  return File;
};

const DocumentUploadPage = () => {
  const { t } = useLanguage();
  const [files, setFiles] = useState<UploadedFile[]>([]);
  const [dragActive, setDragActive] = useState(false);
  const [defaultBatchSettings, setDefaultBatchSettings] = useState({
    category: "",
    department: "",
    priority: ""
  });
  const fileInputRef = useRef<HTMLInputElement>(null);
  const { toast } = useToast();

  const handleDrag = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  }, []);

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);

    const droppedFiles = Array.from(e.dataTransfer.files);
    processFiles(droppedFiles);
  }, []);



  const processFiles = async (fileList: File[]) => {
    // Add files to state immediately with preparing status
    const newFiles: UploadedFile[] = fileList.map(file => ({
      id: Math.random().toString(36).substring(7),
      name: file.name,
      size: file.size,
      type: file.type,
      status: "preparing",
      progress: 0,
      currentStep: 0,
    }));

    setFiles(prev => [...prev, ...newFiles]);

    toast({
      title: t('upload.filesUploading'),
      description: `${fileList.length} ${t('common.upload').toLowerCase()} ${t('upload.filesAdded')}`,
    });

    // Upload each file using real backend service
    for (let i = 0; i < fileList.length; i++) {
      const file = fileList[i];
      const fileId = newFiles[i].id;

      try {
        await documentUploadService.uploadFile(
          file,
          undefined, // category - can be enhanced later
          (id, status, progress, step) => {
            setFiles(prev => prev.map(f =>
              f.id === fileId
                ? { ...f, status, progress, currentStep: step }
                : f
            ));
          },
          (id, metadata) => {
            // On complete - convert metadata to UI format
            const converted = documentUploadService.convertToUploadedFile(metadata, fileId);
            setFiles(prev => prev.map(f =>
              f.id === fileId
                ? { ...f, ...converted }
                : f
            ));
          },
          (id, error) => {
            // On error
            setFiles(prev => prev.map(f =>
              f.id === fileId
                ? { ...f, status: 'error', error, progress: 0 }
                : f
            ));
            toast({
              title: t('upload.uploadFailed'),
              description: error,
              variant: "destructive"
            });
          }
        );
      } catch (error) {
        console.error(`Upload failed for ${file.name}:`, error);
        // Error already handled by onError callback
      }
    }
  };

  const getSampleOCRResults = (fileName: string): UploadedFile['ocrResults'] => {
    const samples: { [key: string]: UploadedFile['ocrResults'] } = {
      "Safety Report": {
        confidence: 94,
        language: "English",
        department: "Safety & Compliance",
        priority: "High",
        priorityScore: 9,
        classification: "Safety Incident Report",
        extractedText: "KOCHI METRO RAIL LIMITED\nSAFETY INCIDENT REPORT - SIR/2024/067\n\nDate: June 15, 2024\nLocation: Aluva Station, Platform 2\nTime: 14:30 IST\n\nINCIDENT SUMMARY:\nA passenger slipped on Platform 2 during monsoon conditions. Minor injury reported.\nImmediate first aid provided by station staff.\n\nDETAILS:\n- Passenger: Mr. Ravi Kumar (Age: 45)\n- Weather: Heavy rainfall\n- Platform condition: Wet surface\n- Injury: Minor bruise on left knee\n- Medical attention: On-site first aid, passenger declined hospital visit\n\nIMMEDIATE ACTIONS TAKEN:\n1. Cordoned off wet area\n2. Deployed additional warning signs\n3. Increased cleaning frequency\n4. Staff briefing on monsoon safety protocols\n\nROOT CAUSE ANALYSIS:\n- Inadequate non-slip surface treatment\n- Delayed response to weather conditions\n- Insufficient drainage on Platform 2\n\nRECOMMENDATIONS:\n1. Install anti-slip mats during monsoon season\n2. Implement real-time weather monitoring system\n3. Review drainage design for Platform 2\n4. Enhance staff training for weather-related safety\n\nPrepared by: John Kumar, Safety Officer\nReviewed by: Dr. Sarah Wilson, Chief Safety Officer\nStatus: Under Investigation",
        keyInfo: {
          "Incident ID": "SIR/2024/067",
          "Date": "June 15, 2024",
          "Location": "Aluva Station Platform 2",
          "Severity": "Minor",
          "Status": "Under Investigation",
          "Reporter": "John Kumar"
        },
        entities: [
          { type: "PERSON", value: "John Kumar", confidence: 0.95 },
          { type: "PERSON", value: "Dr. Sarah Wilson", confidence: 0.92 },
          { type: "LOCATION", value: "Aluva Station", confidence: 0.89 },
          { type: "DATE", value: "June 15, 2024", confidence: 0.98 },
          { type: "LOCATION", value: "Platform 2", confidence: 0.91 },
          { type: "PERSON", value: "Mr. Ravi Kumar", confidence: 0.88 }
        ],
        qualityIssues: []
      },
      "Invoice": {
        confidence: 87,
        language: "Mixed (English/Malayalam)",
        department: "Finance",
        priority: "Medium",
        priorityScore: 6,
        classification: "Bilingual Invoice",
        extractedText: "INVOICE / ഇൻവോയ്സ്\n\nകേരള മെട്രോ റെയിൽ ലിമിറ്റഡ്\nKerala Metro Rail Limited\n\nInvoice No: INV-2024-0892\nDate / തീയതി: 18/06/2024\n\nBill To / ബിൽ ചെയ്യേണ്ടത്:\nവെണ്ടർ നാമം: സപ്ലൈ കോർപ്പറേഷൻ\nSupplier: Supply Corporation\n\nItems / ഇനങ്ങൾ:\n1. സ്റ്റേഷൻ ക്ലീനിംഗ് സപ്ലൈസ് - ₹15,000\n2. Platform maintenance tools - ₹8,500\n3. സേഫ്റ്റി ഇക്വിപ്മെന്റ് - ₹6,200\n\nSubtotal / ഉപആകെ: ₹29,700\nTax / നികുതി (18%): ₹5,346\nGrand Total / ആകെ തുക: ₹35,046\n\nPayment Terms / പേയ്മെന്റ് നിബന്ധനകൾ: 30 days\nDue Date / അവസാന തീയതി: 18/07/2024",
        keyInfo: {
          "Invoice No": "INV-2024-0892",
          "Date": "18/06/2024",
          "Supplier": "Supply Corporation",
          "Subtotal": "₹29,700",
          "Total with Tax": "₹35,046",
          "Due Date": "18/07/2024"
        },
        entities: [
          { type: "DOCUMENT_ID", value: "INV-2024-0892", confidence: 0.97 },
          { type: "ORGANIZATION", value: "Supply Corporation", confidence: 0.91 },
          { type: "AMOUNT", value: "₹35,046", confidence: 0.94 },
          { type: "DATE", value: "18/06/2024", confidence: 0.96 },
          { type: "DATE", value: "18/07/2024", confidence: 0.95 },
          { type: "ORGANIZATION", value: "സപ്ലൈ കോർപ്പറേഷൻ", confidence: 0.87 }
        ],
        qualityIssues: ["Mixed language content", "Some Malayalam characters unclear in scan"]
      },
      "Employee Notice": {
        confidence: 91,
        language: "Malayalam",
        department: "Human Resources",
        priority: "Low",
        priorityScore: 3,
        classification: "HR Notice",
        extractedText: "കൊച്ചി മെട്രോ റെയിൽ ലിമിറ്റഡ്\nജീവനക്കാർക്കുള്ള അറിയിപ്പ്\n\nതീയതി: ജൂൺ 20, 2024\nവിഷയം: വാർഷിക അവധി നയം - 2024\n\nപ്രിയ ജീവനക്കാരേ,\n\n2024-ലെ വാർഷിക അവധി നയത്തിൽ ഇനിപ്പറയുന്ന മാറ്റങ്ങൾ വരുത്തിയിട്ടുണ്ട്:\n\n1. വാർഷിക അവധി: 21 ദിവസം (പഴയത്: 18 ദിവസം)\n2. ഉത്സവ അവധി: 12 ദിവസം\n3. അസുഖ അവധി: 12 ദിവസം\n4. മാതൃത്വ അവധി: 180 ദിവസം\n5. പിതൃത്വ അവധി: 15 ദിവസം\n\nഅവധി അപേക്ഷകൾ:\n- 7 ദിവസം മുമ്പ് അപേക്ഷ നൽകണം\n- അടിയന്തര സാഹചര്യങ്ങളിൽ 24 മണിക്കൂർ മുമ്പ്\n- വാർഷിക അവധി ഡിസംബർ 31-നകം എടുക്കണം\n\nകൂടുതൽ വിവരങ്ങൾക്ക് HR വിഭാഗത്തെ സമീപിക്കുക.\n\nനന്ദി,\nലിസ വോങ്\nഹ്യൂമൻ റിസോഴ്സ് മാനേജർ",
        keyInfo: {
          "തീയതി": "ജൂൺ 20, 2024",
          "വാർഷിക അവധി": "21 ദിവസം",
          "അസുഖ അവധി": "12 ദിവസം",
          "മാതൃത്വ അവധി": "180 ദിവസം",
          "പിതൃത്വ അവധി": "15 ദിവസം",
          "HR മാനേജർ": "ലിസ വോങ്"
        },
        entities: [
          { type: "PERSON", value: "ലിസ വോങ്", confidence: 0.93 },
          { type: "DATE", value: "ജൂൺ 20, 2024", confidence: 0.89 },
          { type: "DATE", value: "21 ദിവസം", confidence: 0.85, normalized_value: "21 days" },
          { type: "DATE", value: "12 ദിവസം", confidence: 0.85, normalized_value: "12 days" },
          { type: "DATE", value: "180 ദിവസം", confidence: 0.88, normalized_value: "180 days" },
          { type: "DATE", value: "15 ദിവസം", confidence: 0.87, normalized_value: "15 days" }
        ],
        qualityIssues: []
      }
    };

    // Debug logging
    console.log('Matching filename:', fileName);

    // Improved filename matching with multiple patterns
    if (fileName.toLowerCase().includes('safety')) {
      return samples['Safety Report'];
    }
    if (fileName.toLowerCase().includes('invoice')) {
      return samples['Invoice'];
    }
    if (fileName.toLowerCase().includes('employee') || fileName.toLowerCase().includes('notice') || fileName.toLowerCase().includes('malayalam')) {
      return samples['Employee Notice'];
    }

    return {
      confidence: 85,
      language: "English",
      department: "General",
      priority: "Medium",
      priorityScore: 5,
      classification: "General Document",
      extractedText: "Document processed successfully. Content extracted and analyzed using OCR technology. This appears to be a general document containing standard business information.",
      keyInfo: {
        "Document Type": "General Document",
        "Status": "Processed",
        "Processing Date": new Date().toLocaleDateString()
      },
      entities: [
        { type: "GENERAL", value: "Document", confidence: 0.80 },
        { type: "GENERAL", value: "Processing", confidence: 0.75 },
        { type: "DATE", value: new Date().toLocaleDateString(), confidence: 0.90 }
      ],
      qualityIssues: []
    };
  };

  const simulateUpload = (fileId: string, fileName: string) => {
    const steps = ["uploading", "ocr", "classification", "extraction", "completed"];
    let stepIndex = 0;

    console.log('Starting simulation for file:', fileName);

    const processStep = () => {
      if (stepIndex >= steps.length - 1) return;

      const currentStatus = steps[stepIndex] as any;

      setFiles(prev => prev.map(file => {
        if (file.id === fileId) {
          return {
            ...file,
            status: currentStatus,
            currentStep: stepIndex,
            progress: ((stepIndex + 1) / steps.length) * 100
          };
        }
        return file;
      }));

      setTimeout(() => {
        stepIndex++;
        if (stepIndex === steps.length - 1) {
          // Add sample OCR results with proper filename matching
          console.log('Getting OCR results for:', fileName);
          const sampleResults = getSampleOCRResults(fileName);
          console.log('OCR results:', sampleResults);

          setFiles(prev => prev.map(file => {
            if (file.id === fileId) {
              return {
                ...file,
                status: "completed",
                currentStep: stepIndex,
                progress: 100,
                ocrResults: sampleResults
              };
            }
            return file;
          }));

          toast({
            title: "Document processed",
            description: `${fileName} has been processed successfully.`,
          });
        } else {
          processStep();
        }
      }, 1000 + Math.random() * 2000); // Variable processing time
    };

    processStep();
  };

  const removeFile = (fileId: string) => {
    setFiles(prev => prev.filter(file => file.id !== fileId));
    toast({
      title: t('upload.fileRemoved'),
      description: t('upload.fileRemovedDesc'),
    });
  };

  const clearAllFiles = () => {
    setFiles([]);
    toast({
      title: t('upload.allFilesCleared'),
      description: t('upload.queueCleared'),
    });
  };

  // Reduced to 3 language variant samples
  const sampleDocuments = [
    {
      name: "Safety Report Q2 2024.pdf",
      size: 2.4 * 1024 * 1024,
      type: "application/pdf",
      department: "Safety & Compliance",
      confidence: 94,
      description: "English safety incident report with detailed analysis",
      icon: Shield
    },
    {
      name: "Invoice Mixed Language.pdf",
      size: 1.2 * 1024 * 1024,
      type: "application/pdf",
      department: "Finance",
      confidence: 87,
      description: "Mixed English/Malayalam invoice demonstrating bilingual OCR",
      icon: IndianRupee
    },
    {
      name: "Employee Notice Malayalam.pdf",
      size: 890 * 1024,
      type: "application/pdf",
      department: "Human Resources",
      confidence: 91,
      description: "Full Malayalam employee notice showcasing native language OCR",
      icon: Users
    }
  ];

  const handleSampleUpload = (sampleDoc: typeof sampleDocuments[0]) => {
    // For sample documents, we can simulate or call a demo endpoint
    // For now, just show a message that backend integration is needed
    toast({
      title: "Sample documents",
      description: "Sample document feature requires backend integration. Please upload a real file instead.",
      variant: "default"
    });
  };

  const handleUploadButtonClick = () => {
    const input = document.createElement('input');
    input.type = 'file';
    input.multiple = true;
    input.accept = '.pdf,.doc,.docx,.xls,.xlsx,.ppt,.pptx,.txt,.jpg,.jpeg,.png';
    input.onchange = (event) => {
      const files = (event.target as HTMLInputElement).files;
      if (files) {
        processFiles(Array.from(files));
      }
    };
    input.click();
  };

  const getDepartmentBadgeColor = (department: string) => {
    const colors: { [key: string]: string } = {
      "Safety & Compliance": "bg-destructive/10 text-destructive border-destructive/20",
      "Engineering": "bg-primary/10 text-primary border-primary/20",
      "Finance": "bg-success/10 text-success border-success/20",
      "Human Resources": "bg-secondary text-secondary-foreground border-secondary",
      "Operations": "bg-warning/10 text-warning border-warning/20"
    };
    return colors[department] || "bg-muted text-muted-foreground border-muted";
  };

  return (
    <div className="space-y-4 lg:space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl sm:text-3xl lg:text-4xl font-bold text-foreground">{t('page.upload.title')}</h1>
          <p className="text-sm sm:text-base lg:text-lg text-muted-foreground">{t('page.upload.description')}</p>
        </div>
        {files.length > 0 && (
          <Button variant="govt-outline" onClick={clearAllFiles} className="w-full sm:w-auto">
            {t('upload.clearAll')} ({files.length})
          </Button>
        )}
      </div>

      <Tabs defaultValue="upload" className="space-y-4">
        <TabsList className="w-full grid grid-cols-3 sm:inline-flex sm:w-auto">
          <TabsTrigger value="upload" className="text-xs sm:text-sm">
            <span className="hidden sm:inline">{t('upload.uploadFiles')}</span>
            <span className="sm:hidden">Upload</span>
          </TabsTrigger>
          <TabsTrigger value="batch" className="text-xs sm:text-sm">
            <span className="hidden sm:inline">{t('upload.batchProcessing')}</span>
            <span className="sm:hidden">Batch</span>
          </TabsTrigger>
          <TabsTrigger value="settings" className="text-xs sm:text-sm">
            <span className="hidden sm:inline">{t('upload.uploadSettings')}</span>
            <span className="sm:hidden">Settings</span>
          </TabsTrigger>
        </TabsList>

        <TabsContent value="upload" className="space-y-6">
          {/* Enhanced Upload Area */}
          <Card>
            <CardContent className="p-6">
              <div
                className={`border-2 border-dashed rounded-lg p-8 text-center transition-all duration-200 ${dragActive
                  ? "border-primary bg-primary/5 scale-105"
                  : "border-border hover:border-primary/50 hover:bg-primary/5"
                  }`}
                onDragEnter={handleDrag}
                onDragLeave={handleDrag}
                onDragOver={handleDrag}
                onDrop={handleDrop}
              >
                <Upload className={`h-12 w-12 mx-auto mb-4 transition-colors ${dragActive ? "text-primary" : "text-muted-foreground"
                  }`} />
                <h3 className="text-lg font-semibold mb-2">{t('page.upload.dragDrop')}</h3>
                <p className="text-muted-foreground mb-4">
                  {t('page.upload.orBrowse')}
                </p>
                <Button
                  onClick={handleUploadButtonClick}
                >
                  <Plus className="h-4 w-4 mr-2" />
                  {t('page.upload.selectFiles')}
                </Button>
                <p className="text-xs text-muted-foreground mt-4">
                  <strong>{t('upload.supportedFormats')}:</strong> PDF, DOC, DOCX, XLS, XLSX, PPT, PPTX, TXT, JPG, PNG<br />
                  <strong>{t('upload.maxFileSize')}:</strong> 50 MB {t('common.per')} {t('common.upload').toLowerCase()}
                </p>
              </div>
            </CardContent>
          </Card>

          {/* Enhanced File Processing Queue */}
          {files.length > 0 && (
            <Card>
              <CardHeader>
                <div className="flex items-center justify-between">
                  <div>
                    <CardTitle>{t('upload.processingQueue')}</CardTitle>
                    <CardDescription>
                      {files.filter(f => f.status === "completed").length} {t('common.of')} {files.length} {t('upload.filesProcessed')}
                    </CardDescription>
                  </div>
                  <div className="flex gap-2">
                    <Badge variant="outline">
                      {files.filter(f => f.status !== "completed" && f.status !== "error").length} processing
                    </Badge>
                    <Badge variant="outline" className="bg-success/10 text-success">
                      {files.filter(f => f.status === "completed").length} {t('upload.completed')}
                    </Badge>
                    {files.filter(f => f.status === "error").length > 0 && (
                      <Badge variant="destructive">
                        {files.filter(f => f.status === "error").length} {t('upload.errors')}
                      </Badge>
                    )}
                  </div>
                </div>
              </CardHeader>
              <CardContent className="space-y-4">
                {files.map((file) => (
                  <FileProcessingCard key={file.id} file={file} onRemove={removeFile} />
                ))}
              </CardContent>
            </Card>
          )}
        </TabsContent>

        <TabsContent value="batch" className="space-y-4">
          <Card>
              <CardHeader>
                <CardTitle>{t('upload.batch.title')}</CardTitle>
                <CardDescription>{t('upload.batch.description')}</CardDescription>
              </CardHeader>
            <CardContent className="space-y-6">
              <div className="grid gap-4 md:grid-cols-2">
                <div className="space-y-2">
                  <Label htmlFor="department">Default Department</Label>
                  <Select>
                    <SelectTrigger>
                      <SelectValue placeholder="Select department" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="operations">Operations</SelectItem>
                      <SelectItem value="finance">Finance</SelectItem>
                      <SelectItem value="hr">Human Resources</SelectItem>
                      <SelectItem value="engineering">Engineering</SelectItem>
                      <SelectItem value="safety">Safety & Compliance</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <div className="space-y-2">
                  <Label htmlFor="priority">Default Priority</Label>
                  <Select>
                    <SelectTrigger>
                      <SelectValue placeholder="Select priority" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="high">High</SelectItem>
                      <SelectItem value="medium">Medium</SelectItem>
                      <SelectItem value="low">Low</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
              </div>
              <div className="space-y-2">
                <Label htmlFor="tags">Default Tags (comma-separated)</Label>
                <Input
                  id="tags"
                  placeholder="e.g., quarterly-report, review-required, confidential"
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="description">Batch Description</Label>
                <Textarea
                  id="description"
                  placeholder="Describe this batch of documents..."
                  rows={3}
                />
              </div>
              <Button className="w-full">
                {t('upload.applyBatchSettings')}
              </Button>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="settings" className="space-y-4">
          <Card>
              <CardHeader>
                <CardTitle>{t('upload.settings.title')}</CardTitle>
                <CardDescription>{t('upload.settings.description')}</CardDescription>
              </CardHeader>
            <CardContent className="space-y-6">
              <div className="grid gap-4 sm:gap-6 grid-cols-1 md:grid-cols-2">
                <div className="space-y-4">
                  <div className="space-y-2">
                    <Label>Auto-processing Mode</Label>
                    <Select defaultValue="enabled">
                      <SelectTrigger>
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="enabled">Fully Automatic</SelectItem>
                        <SelectItem value="manual">Manual Review Required</SelectItem>
                        <SelectItem value="conditional">Conditional (based on confidence)</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                  <div className="space-y-2">
                    <Label>OCR Processing</Label>
                    <Select defaultValue="auto">
                      <SelectTrigger>
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="auto">All Documents</SelectItem>
                        <SelectItem value="images-only">Images & Scanned PDFs Only</SelectItem>
                        <SelectItem value="disabled">Disabled</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                </div>
                <div className="space-y-4">
                  <div className="space-y-2">
                    <Label>File Size Limit (MB)</Label>
                    <Input type="number" defaultValue="50" />
                  </div>
                  <div className="space-y-2">
                    <Label>Confidence Threshold (%)</Label>
                    <Input type="number" defaultValue="70" min="1" max="100" />
                  </div>
                </div>
              </div>
              <div className="space-y-2">
                <Label>Document Retention Policy</Label>
                <Select defaultValue="permanent">
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="permanent">Permanent Storage</SelectItem>
                    <SelectItem value="5-years">5 Years</SelectItem>
                    <SelectItem value="7-years">7 Years (Compliance Default)</SelectItem>
                    <SelectItem value="10-years">10 Years</SelectItem>
                    <SelectItem value="custom">Custom Period</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <Button className="w-full">
                {t('common.saveSettings')}
              </Button>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default DocumentUploadPage;
