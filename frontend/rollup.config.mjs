import nodeResolve from "@rollup/plugin-node-resolve";
import typescript from "@rollup/plugin-typescript";

/**
 * The panel is loaded by Home Assistant with `<script type="module">`, so the
 * bundle is a single ES module without imports and without a sourcemap.
 */
export default {
  input: "src/index.ts",
  output: {
    file: "../custom_components/button_hub/panel/button_hub-panel.js",
    format: "es",
    sourcemap: false,
    banner: "/* button_hub panel - generated from frontend/src, do not edit by hand */",
  },
  plugins: [
    nodeResolve(),
    typescript({
      tsconfig: "./tsconfig.json",
      sourceMap: false,
      inlineSources: false,
    }),
  ],
};
