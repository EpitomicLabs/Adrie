import { describe, expect, test } from "bun:test";

import {
  RendererConfigInvalid,
  loadArtifactRoot,
  loadProbeConfig,
  loadRendererConfig,
  loadRendererMode,
  withAdrieNames,
} from "./config";

const COMPLETE = {
  ADRIE_RENDERER_INTERNAL_CREDENTIAL: "internal-credential-value",
  ADRIE_RENDERER_CONTROL_PLANE_URL: "http://api:8000",
  ADRIE_CONTROL_PLANE_ARTIFACT_ROOT: "/srv/artifacts",
};

describe("loadRendererConfig", () => {
  test("reads the four settings the renderer is allowed to know", () => {
    const config = loadRendererConfig(COMPLETE);
    expect(config.controlPlaneUrl).toBe("http://api:8000");
    expect(config.artifactRoot).toBe("/srv/artifacts");
    expect(config.rendererVersion).toBe("remotion-4.0.550");
    expect(config.port).toBe(8080);
    expect(config.deadlineSeconds).toBe(900);
  });

  test("refuses to start without the internal credential", () => {
    const { ADRIE_RENDERER_INTERNAL_CREDENTIAL: _omitted, ...rest } = COMPLETE;
    expect(() => loadRendererConfig(rest)).toThrow(RendererConfigInvalid);
  });

  test("refuses a credential too short to be a secret", () => {
    expect(() =>
      loadRendererConfig({ ...COMPLETE, ADRIE_RENDERER_INTERNAL_CREDENTIAL: "short" }),
    ).toThrow(RendererConfigInvalid);
  });

  test("refuses a control-plane URL that is not a plain http origin", () => {
    for (const url of ["file:///etc/passwd", "http://user:pass@api:8000", "not-a-url", ""]) {
      expect(() =>
        loadRendererConfig({ ...COMPLETE, ADRIE_RENDERER_CONTROL_PLANE_URL: url }),
      ).toThrow(RendererConfigInvalid);
    }
  });

  test("refuses an artifact root that is not an absolute directory path", () => {
    expect(() =>
      loadRendererConfig({ ...COMPLETE, ADRIE_CONTROL_PLANE_ARTIFACT_ROOT: "relative/root" }),
    ).toThrow(RendererConfigInvalid);
  });

  test("keeps the deadline inside the bounds the control plane also enforces", () => {
    expect(
      loadRendererConfig({ ...COMPLETE, ADRIE_RENDER_MAX_SECONDS: "1200" }).deadlineSeconds,
    ).toBe(1200);
    for (const seconds of ["10", "99999", "abc"]) {
      expect(() => loadRendererConfig({ ...COMPLETE, ADRIE_RENDER_MAX_SECONDS: seconds })).toThrow(
        RendererConfigInvalid,
      );
    }
  });

  test("offers no way to point the renderer at another composition", () => {
    const config = loadRendererConfig({
      ...COMPLETE,
      ADRIE_RENDERER_COMPOSITION_ENTRY: "/tmp/attacker/register.tsx",
    });
    expect(JSON.stringify(config)).not.toContain("attacker");
    expect(Object.keys(config)).not.toContain("compositionEntryPoint");
  });

  test("never reads a database, creator, provider, or registry credential", () => {
    const config = loadRendererConfig({
      ...COMPLETE,
      ADRIE_EDITOR_DATABASE_URL: "postgresql://user:secret@db:5432/thoth",
      ADRIE_CONTROL_PLANE_API_KEY: "creator-key",
      ADRIE_PROMPT_PROVIDER_SECRETS: '{"novita":"provider-secret"}',
      DOCKER_HOST: "unix:///var/run/docker.sock",
    });
    const serialized = JSON.stringify(config);
    for (const secret of ["postgresql", "creator-key", "provider-secret", "docker.sock"]) {
      expect(serialized).not.toContain(secret);
    }
  });
});

describe("the renderer mode", () => {
  test("is render unless probe is asked for, and nothing else is accepted", () => {
    expect(loadRendererMode({})).toBe("render");
    expect(loadRendererMode({ ADRIE_RENDERER_MODE: "" })).toBe("render");
    expect(loadRendererMode({ ADRIE_RENDERER_MODE: "render" })).toBe("render");
    expect(loadRendererMode({ ADRIE_RENDERER_MODE: "probe" })).toBe("probe");
    for (const mode of ["Probe", "sandbox", "both"]) {
      expect(() => loadRendererMode({ ADRIE_RENDERER_MODE: mode })).toThrow(RendererConfigInvalid);
    }
  });

  test("probe needs only its own credential: no control plane, no artifact root, not the internal one", () => {
    const config = loadProbeConfig({ ADRIE_RENDERER_SANDBOX_CREDENTIAL: "sandbox-credential-value" });
    expect(config).toEqual({ port: 8080, credential: "sandbox-credential-value" });
    for (const credential of [undefined, "", "   ", "short"]) {
      expect(() => loadProbeConfig({ ADRIE_RENDERER_SANDBOX_CREDENTIAL: credential })).toThrow(
        RendererConfigInvalid,
      );
    }
    expect(() =>
      loadProbeConfig({ ADRIE_RENDERER_INTERNAL_CREDENTIAL: "internal-credential-value" }),
    ).toThrow(RendererConfigInvalid);
  });
});

describe("loadArtifactRoot", () => {
  test("reads the one output root without demanding any capability", () => {
    // The template-release verifier renders offline and reports to nobody, so
    // it must not need the credential or control-plane URL a render job needs.
    expect(loadArtifactRoot({ ADRIE_CONTROL_PLANE_ARTIFACT_ROOT: "/srv/artifacts" })).toBe(
      "/srv/artifacts",
    );
  });

  test("applies the same root rules the render service applies", () => {
    for (const value of [
      undefined,
      "",
      "relative/path",
      "/srv/artifacts/",
      "/srv/../escape",
      "/srv/./artifacts",
      "/srv//artifacts",
      "C:\srv\artifacts",
    ]) {
      expect(() => loadArtifactRoot({ ADRIE_CONTROL_PLANE_ARTIFACT_ROOT: value })).toThrow(
        RendererConfigInvalid,
      );
    }
  });
});

describe("withAdrieNames", () => {
  test("fills a missing new name from its old name", () => {
    expect(withAdrieNames({ THOTH_RENDERER_PORT: "9000" }).ADRIE_RENDERER_PORT).toBe("9000");
  });

  test("keeps the new value when both names match", () => {
    const env = withAdrieNames({ ADRIE_RENDERER_PORT: "9000", THOTH_RENDERER_PORT: "9000" });
    expect(env.ADRIE_RENDERER_PORT).toBe("9000");
  });

  test("uses the old value when the new one is empty", () => {
    const env = withAdrieNames({ ADRIE_RENDERER_PORT: "", THOTH_RENDERER_PORT: "9000" });
    expect(env.ADRIE_RENDERER_PORT).toBe("9000");
  });

  test("refuses a pair that differs, naming both and showing neither value", () => {
    let message = "";
    try {
      withAdrieNames({ ADRIE_RENDERER_PORT: "9000", THOTH_RENDERER_PORT: "9001" });
    } catch (error) {
      expect(error).toBeInstanceOf(RendererConfigInvalid);
      message = (error as Error).message;
    }
    expect(message).toContain("ADRIE_RENDERER_PORT");
    expect(message).toContain("THOTH_RENDERER_PORT");
    expect(message).not.toContain("9000");
    expect(message).not.toContain("9001");
  });

  test("builds the same config from the old names", () => {
    const old = Object.fromEntries(
      Object.entries(COMPLETE).map(([name, value]) => [name.replace(/^ADRIE_/, "THOTH_"), value]),
    );
    expect(loadRendererConfig(withAdrieNames(old))).toEqual(loadRendererConfig(COMPLETE));
  });
});
