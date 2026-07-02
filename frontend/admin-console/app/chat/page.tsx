
"use client";
import React from "react";
import Widget from "../../components/Widget";
import { useRouter } from "next/navigation";


export default function ChatPage() {
  const router = useRouter();
  return (
    <div className="min-h-screen bg-gray-100 flex flex-col items-center justify-center">
      <div className="flex flex-col items-center">
        <button
          className="mb-6 px-4 py-2 bg-blue-500 text-white rounded shadow"
          onClick={() => router.push("/dashboard")}
        >
          Back
        </button>
        <Widget />
      </div>
    </div>
  );
}
