"use client"

import { useState } from "react"
import {
  Upload,
  FileText,
  Search,
  LayoutGrid,
  List,
  MoreHorizontal,
  Download,
  Trash2,
  Sparkles,
  Eye,
  File,
  FileSpreadsheet,
  FileCode,
  ImageIcon,
} from "lucide-react"
import {
  Card,
  CardContent,
  CardTitle,
} from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Badge } from "@/components/ui/badge"
import { Skeleton } from "@/components/ui/skeleton"
import { Progress } from "@/components/ui/progress"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { DataTable } from "@/components/dashboard/data-table"
import { useDocuments, useDeleteDocument } from "@/hooks/use-api"
import { formatDate, formatNumber, getInitials, cn } from "@/lib/utils"
import type { ColumnDef } from "@tanstack/react-table"
import type { Document } from "@/types"

const fileIcons: Record<string, React.ElementType> = {
  "application/pdf": FileText,
  "image/png": ImageIcon,
  "image/jpeg": ImageIcon,
  "text/csv": FileSpreadsheet,
  "application/json": FileCode,
}

function getFileIcon(mimeType: string) {
  const Icon = fileIcons[mimeType] || File
  return Icon
}

const statusVariant: Record<string, "info" | "success" | "warning" | "secondary"> = {
  processing: "info",
  ready: "success",
  error: "warning",
}

export default function DocumentsPage() {
  const [viewMode, setViewMode] = useState<"grid" | "list">("list")
  const [searchQuery, setSearchQuery] = useState("")
  const [isDragging, setIsDragging] = useState(false)
  const [uploadProgress, setUploadProgress] = useState<number | null>(null)

  const { data: documentsData, isLoading } = useDocuments({
    page: 1,
    size: 50,
    search: searchQuery || undefined,
  })
  const deleteDocument = useDeleteDocument()

  const handleUpload = () => {
    setUploadProgress(0)
    const interval = setInterval(() => {
      setUploadProgress((prev) => {
        if (prev === null || prev >= 100) {
          clearInterval(interval)
          setTimeout(() => setUploadProgress(null), 1000)
          return 100
        }
        return prev + Math.random() * 15
      })
    }, 300)
  }

  const columns: ColumnDef<Document>[] = [
    {
      accessorKey: "file_name",
      header: "Name",
      cell: ({ row }) => {
        const Icon = getFileIcon(row.original.mime_type)
        return (
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-muted">
              <Icon className="h-4 w-4 text-muted-foreground" />
            </div>
            <div>
              <p className="text-sm font-medium">{row.original.title || row.original.file_name}</p>
              <p className="text-xs text-muted-foreground">
                {formatNumber(row.original.file_size)} bytes
              </p>
            </div>
          </div>
        )
      },
    },
    {
      accessorKey: "mime_type",
      header: "Type",
      cell: ({ row }) => (
        <span className="text-sm capitalize text-muted-foreground">
          {row.original.mime_type.split("/").pop()}
        </span>
      ),
    },
    {
      accessorKey: "status",
      header: "Status",
      cell: ({ row }) => (
        <Badge variant={statusVariant[row.original.status]}>
          {row.original.status}
        </Badge>
      ),
    },
    {
      accessorKey: "created_at",
      header: "Uploaded",
      cell: ({ row }) => (
        <span className="text-sm text-muted-foreground">
          {formatDate(row.original.created_at)}
        </span>
      ),
    },
    {
      id: "actions",
      cell: ({ row }) => (
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="ghost" size="icon" className="h-8 w-8">
              <MoreHorizontal className="h-4 w-4" />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end">
            <DropdownMenuItem>
              <Eye className="mr-2 h-4 w-4" /> View
            </DropdownMenuItem>
            <DropdownMenuItem>
              <Download className="mr-2 h-4 w-4" /> Download
            </DropdownMenuItem>
            <DropdownMenuItem>
              <Sparkles className="mr-2 h-4 w-4" /> Generate Summary
            </DropdownMenuItem>
            <DropdownMenuSeparator />
            <DropdownMenuItem
              className="text-destructive"
              onClick={() => deleteDocument.mutate(row.original.id)}
            >
              <Trash2 className="mr-2 h-4 w-4" /> Delete
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      ),
    },
  ]

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Documents</h1>
          <p className="text-muted-foreground">
            Upload, manage, and analyze your documents.
          </p>
        </div>
        <Button onClick={handleUpload} loading={uploadProgress !== null && uploadProgress < 100}>
          <Upload className="mr-2 h-4 w-4" /> Upload
        </Button>
      </div>

      {uploadProgress !== null && (
        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center gap-4">
              <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary/10">
                <Upload className="h-5 w-5 text-primary" />
              </div>
              <div className="flex-1">
                <div className="flex items-center justify-between text-sm">
                  <span className="font-medium">Uploading document...</span>
                  <span>{Math.round(uploadProgress)}%</span>
                </div>
                <Progress
                  value={uploadProgress}
                  className="mt-1"
                  indicatorClassName={
                    uploadProgress === 100 ? "bg-emerald-500" : undefined
                  }
                />
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      <div
        className={cn(
          "relative rounded-lg border-2 border-dashed p-8 text-center transition-colors",
          isDragging
            ? "border-primary bg-primary/5"
            : "border-muted-foreground/25 hover:border-muted-foreground/50",
        )}
        onDragOver={(e) => { e.preventDefault(); setIsDragging(true) }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={(e) => {
          e.preventDefault()
          setIsDragging(false)
          handleUpload()
        }}
      >
        <Upload className="mx-auto h-8 w-8 text-muted-foreground/50" />
        <p className="mt-2 text-sm text-muted-foreground">
          Drag and drop files here, or click to browse
        </p>
        <p className="text-xs text-muted-foreground/60 mt-1">
          PDF, images, CSV, JSON up to 50MB
        </p>
      </div>

      <div className="flex items-center justify-between">
        <div className="relative max-w-sm">
          <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
          <Input
            placeholder="Search documents..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="pl-8 h-9"
          />
        </div>
        <div className="flex items-center gap-1 rounded-lg border p-1">
          <Button
            variant={viewMode === "list" ? "secondary" : "ghost"}
            size="icon"
            className="h-8 w-8"
            onClick={() => setViewMode("list")}
          >
            <List className="h-4 w-4" />
          </Button>
          <Button
            variant={viewMode === "grid" ? "secondary" : "ghost"}
            size="icon"
            className="h-8 w-8"
            onClick={() => setViewMode("grid")}
          >
            <LayoutGrid className="h-4 w-4" />
          </Button>
        </div>
      </div>

      {viewMode === "list" ? (
        <DataTable
          columns={columns}
          data={documentsData?.items ?? []}
          isLoading={isLoading}
          emptyMessage="No documents found. Upload your first document to get started."
        />
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {isLoading
            ? Array.from({ length: 8 }).map((_, i) => (
                <Card key={i}>
                  <CardContent className="p-4">
                    <Skeleton className="h-24 w-full rounded-lg" />
                    <Skeleton className="mt-3 h-4 w-3/4" />
                    <Skeleton className="mt-1 h-3 w-1/2" />
                  </CardContent>
                </Card>
              ))
            : documentsData?.items.map((doc) => {
                const Icon = getFileIcon(doc.mime_type)
                return (
                  <Card key={doc.id} className="group">
                    <CardContent className="p-4">
                      <div className="flex h-24 items-center justify-center rounded-lg bg-muted/50">
                        <Icon className="h-8 w-8 text-muted-foreground" />
                      </div>
                      <div className="mt-3">
                        <p className="text-sm font-medium truncate">
                          {doc.title || doc.file_name}
                        </p>
                        <div className="mt-1 flex items-center gap-2">
                          <Badge variant={statusVariant[doc.status]} className="text-[10px]">
                            {doc.status}
                          </Badge>
                          <span className="text-xs text-muted-foreground">
                            {formatNumber(doc.file_size)} bytes
                          </span>
                        </div>
                      </div>
                      <div className="mt-3 flex gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                        <Button variant="ghost" size="icon" className="h-7 w-7">
                          <Eye className="h-3.5 w-3.5" />
                        </Button>
                        <Button variant="ghost" size="icon" className="h-7 w-7">
                          <Download className="h-3.5 w-3.5" />
                        </Button>
                        <Button
                          variant="ghost"
                          size="icon"
                          className="h-7 w-7 text-destructive"
                          onClick={() => deleteDocument.mutate(doc.id)}
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </Button>
                      </div>
                    </CardContent>
                  </Card>
                )
              })}
        </div>
      )}
    </div>
  )
}
