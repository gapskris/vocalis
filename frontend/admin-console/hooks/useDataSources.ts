"use client";

import { useState, useEffect, useCallback } from "react";
import { fetchWithAuth } from "@/lib/api";
import { useToast } from "./useToast";

export interface DataSource {
  id: number;
  name: string;
  type: string;
  status: string;
  error?: string;
  uploaded_at: string | null;
}

interface UseDataSourcesProps {
  botId: number;
  showSources: boolean;
}

export function useDataSources({ botId, showSources }: UseDataSourcesProps) {
  const [dataSources, setDataSources] = useState<DataSource[]>([]);
  const [uploadProgress, setUploadProgress] = useState<number | null>(null);
  const toast = useToast();

  const fetchDataSources = useCallback(async () => {
    try {
      if (!botId) return;
      const backendUrl = "/api/proxy";

      const [docsRes, connRes] = await Promise.all([
        fetchWithAuth(`${backendUrl}/api/bots/${botId}/data-sources`, { method: "GET" }),
        fetchWithAuth(`${backendUrl}/api/bots/${botId}/connectors`, { method: "GET" }),
      ]);

      let allSources: DataSource[] = [];

      if (docsRes.ok) {
        const docs = await docsRes.json();
        const docSources = docs.map((d: any) => ({
          id: d.id,
          name: d.source_name,
          type: d.source_type || "file",
          status: d.status,
          error: d.error_message,
          uploaded_at: d.uploaded_at,
        }));
        allSources = [...docSources];
      }

      if (connRes.ok) {
        const connectors = await connRes.json();
        const connSources = connectors.map((c: any) => ({
          id: c.id,
          name:
            c.source_config?.url ||
            c.url ||
            (c.connector_type === "drive" ? "Google Drive" : "Sync Job"),
          type: "connector",
          status: c.last_sync_status || "pending",
          uploaded_at: c.created_at,
        }));
        allSources = [...allSources, ...connSources];
      }

      setDataSources(allSources);
    } catch (error) {
      console.error("Error loading data sources:", error);
    }
  }, [botId]);

  useEffect(() => {
    if (botId) {
      fetchDataSources();
    }
  }, [botId, fetchDataSources]);

  // Poll every 5 s while any source is still processing
  useEffect(() => {
    let interval: NodeJS.Timeout | null = null;

    const hasPendingSyncs = dataSources.some((ds) =>
      ["pending", "in_progress", "syncing"].includes(ds.status?.toLowerCase())
    );

    if (showSources && hasPendingSyncs) {
      interval = setInterval(() => {
        fetchDataSources();
      }, 5000);
    }

    return () => {
      if (interval) clearInterval(interval);
    };
  }, [showSources, dataSources, fetchDataSources]);

  const deleteDataSource = async (targetId: number, name: string, type: string) => {
    try {
      const backendUrl = "/api/proxy";
      const endpoint =
        type === "connector"
          ? `${backendUrl}/api/connectors/${targetId}`
          : `${backendUrl}/api/data-sources/${targetId}`;

      const res = await fetchWithAuth(endpoint, { method: "DELETE" });
      if (res.ok) {
        toast.success(`Deleted ${name} successfully.`);
        await fetchDataSources();
      } else {
        toast.error(`Failed to delete ${name}.`);
      }
    } catch (error) {
      console.error("Error deleting data source:", error);
      toast.error("Network error while deleting data source.");
    }
  };

  /**
   * Upload via XMLHttpRequest so we can report real-time progress (0-100 %).
   * fetch() does not expose upload progress events.
   */
  const uploadDocument = (
    file: File | null,
    url: string
  ): Promise<{ success: boolean; message: string }> => {
    if (!file && !url)
      return Promise.resolve({ success: false, message: "No file or URL provided" });

    return new Promise((resolve) => {
      const formData = new FormData();
      if (file) formData.append("file", file);
      if (url) formData.append("url", url);
      formData.append("bot_id", botId.toString());

      let token: string | null = null;
      try {
        token = localStorage.getItem("access_token");
      } catch {
        /* SSR – no localStorage */
      }

      const xhr = new XMLHttpRequest();
      xhr.open("POST", "/api/proxy/api/upload", true);
      if (token) xhr.setRequestHeader("Authorization", `Bearer ${token}`);

      // Start at 0 % as soon as we begin
      setUploadProgress(0);

      xhr.upload.onprogress = (e: ProgressEvent) => {
        if (e.lengthComputable) {
          setUploadProgress(Math.round((e.loaded / e.total) * 100));
        }
      };

      xhr.onload = async () => {
        setUploadProgress(null);
        try {
          const data = JSON.parse(xhr.responseText);
          if (xhr.status === 200 || data.status === "success") {
            await fetchDataSources();
            resolve({ success: true, message: data.message || "Uploaded successfully" });
          } else {
            resolve({ success: false, message: data.message || "Upload failed" });
          }
        } catch {
          resolve({ success: false, message: "Invalid server response" });
        }
      };

      xhr.onerror = () => {
        setUploadProgress(null);
        resolve({ success: false, message: "Network error during upload" });
      };

      xhr.send(formData);
    });
  };

  return {
    dataSources,
    uploadProgress,
    fetchDataSources,
    deleteDataSource,
    uploadDocument,
  };
}
