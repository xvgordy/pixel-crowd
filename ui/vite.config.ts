import react from "@vitejs/plugin-react-swc";
import { defineConfig } from "vite";

export default defineConfig({ base: "./", plugins: [react()], build: { target: "safari15", assetsInlineLimit: 1e7, cssCodeSplit: false, modulePreload: false, rollupOptions: { output: { format: "iife", inlineDynamicImports: true } } } });
