using UnityEngine;
using UnityEditor;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using System.IO;

// VisualKit: editor-side visual helper for the unity_pagoda arm (U4).
// Lives in project/Assets/Editor/VisualKit.cs (the harness copies it there
// before the Editor starts; do not copy it yourself). Call its static
// methods from your own Editor scripts, e.g. VisualKit.ApplyLook("dusk").
//
// GLOW RULE: anything that must read as lit -- lanterns, lit windows, the
// sky sun disc, foam on the pond -- needs BOTH an HDR emissive material
// (EmissiveMaterial, AddLantern, SetSky) AND the global Volume with Bloom
// (ApplyLook). Bloom only blooms HDR values above its threshold; a plain
// orange diffuse ball under a threshold of 1.0 does not glow. Water reads
// as water with a dark, smooth, metallic material (WaterMaterial) plus a
// ReflectionProbe so it catches the lantern glints instead of flat grey.
// URP 17.0.4 / built-in modules only. No Cinemachine dependency.
public static class VisualKit
{
    // ----------------------------------------------------------------
    // Look: global post-processing Volume, saved under Assets/Looks.
    // Presets: "dusk", "night", "goldenhour", "underwater", "space".
    // Also enables renderPostProcessing on the main camera so the
    // Volume actually affects the Game view. Call once per scene build.
    // ----------------------------------------------------------------
    public static void ApplyLook(string preset)
    {
        if (string.IsNullOrEmpty(preset))
            preset = "dusk";
        preset = preset.Trim().ToLowerInvariant();
        if (preset != "dusk" && preset != "night" && preset != "goldenhour"
            && preset != "underwater" && preset != "space")
            preset = "dusk";

        EnsureFolder("Assets/Looks");
        VolumeProfile profile = new VolumeProfile();

        if (preset == "dusk")
        {
            BuildLook(profile, 0.85f, 0.85f, 0.70f,
                0.30f, 0.40f, TonemappingMode.ACES,
                0.15f, 12f, 10f, new Color(1.00f, 0.96f, 0.90f), 0.15f, true, 12f);
        }
        else if (preset == "night")
        {
            BuildLook(profile, 0.70f, 1.20f, 0.80f,
                0.45f, 0.50f, TonemappingMode.ACES,
                -0.20f, 18f, 4f, new Color(0.92f, 0.96f, 1.05f), 0.25f, true, 10f);
        }
        else if (preset == "goldenhour")
        {
            BuildLook(profile, 0.90f, 0.70f, 0.60f,
                0.28f, 0.40f, TonemappingMode.ACES,
                0.35f, 8f, 14f, new Color(1.05f, 0.94f, 0.80f), 0.12f, true, 8f);
        }
        else if (preset == "underwater")
        {
            BuildLook(profile, 0.75f, 0.60f, 0.75f,
                0.50f, 0.55f, TonemappingMode.Neutral,
                0.00f, 5f, -10f, new Color(0.82f, 1.00f, 0.98f), 0.20f, false, 0f);
        }
        else // space
        {
            BuildLook(profile, 0.60f, 1.40f, 0.50f,
                0.55f, 0.45f, TonemappingMode.ACES,
                -0.10f, 25f, -20f, Color.white, 0.30f, false, 0f);
        }

        string path = "Assets/Looks/" + preset + "_profile.asset";
        if (AssetDatabase.LoadAssetAtPath<VolumeProfile>(path) != null)
            AssetDatabase.DeleteAsset(path);
        AssetDatabase.CreateAsset(profile, path);
        AssetDatabase.Refresh();

        Volume volume = GetOrCreateVolume();
        volume.isGlobal = true;
        volume.priority = 0;
        volume.sharedProfile = profile;

        EnablePostProcessingOnMainCamera();
    }

    [MenuItem("Tools/VisualKit/Apply Dusk Look")]
    public static void ApplyDusk()
    {
        ApplyLook("dusk");
    }

    [MenuItem("Tools/VisualKit/Describe")]
    public static void DescribeToConsole()
    {
        Debug.Log(Describe());
    }

    // One-line API summary; the model can log this from its own script.
    public static string Describe()
    {
        return "VisualKit.ApplyLook(string preset), dusk/night/goldenhour/underwater/space"
            + "; Volume + main-camera post-processing.\n"
            + "EmissiveMaterial(Color,intensity) -> HDR emissive URP Lit material (glow).\n"
            + "AddLantern(Vector3,Color,intensity,range,size) -> sphere + point light.\n"
            + "WaterMaterial(Color deep,float smoothness) -> dark smooth metallic URP Lit.\n"
            + "AddReflectionProbe(Vector3 centre,Vector3 size,int resolution) -> realtime probe.\n"
            + "SetSky(Color zenith,Color horizon,Color ground,float sunElevation,Color sunColor).\n"
            + "SetFog(Color colour,float density) -> exponential-squared fog.\n"
            + "Scatter(prefab,count,seed,centre,radius,minScale,maxScale,avoidCentreRadius ring).\n"
            + "Describe() -> this text. Glow needs emission + bloom together.";
    }

    // ----------------------------------------------------------------
    // Materials and lights.
    // ----------------------------------------------------------------

    // HDR emissive URP Lit material: bloom picks up values above threshold.
    public static Material EmissiveMaterial(Color color, float intensity)
    {
        Shader sh = Shader.Find("Universal Render Pipeline/Lit");
        Material m = new Material(sh);
        m.color = color;
        m.SetColor("_BaseColor", color);
        m.EnableKeyword("_EMISSION");
        m.SetColor("_EmissionColor",
            new Color(color.r * intensity, color.g * intensity,
                color.b * intensity, color.a));
        return m;
    }

    // A lantern that really glows: small emissive mesh plus a point light.
    public static GameObject AddLantern(Vector3 pos, Color color, float intensity,
        float range, float size)
    {
        GameObject go = GameObject.CreatePrimitive(PrimitiveType.Sphere);
        go.name = "Lantern";
        go.transform.position = pos;
        go.transform.localScale = Vector3.one * size;
        Collider col = go.GetComponent<Collider>();
        if (col != null)
            Object.DestroyImmediate(col);
        Renderer renderer = go.GetComponent<Renderer>();
        renderer.sharedMaterial = EmissiveMaterial(color, intensity);
        Light light = go.AddComponent<Light>();
        light.type = LightType.Point;
        light.color = color;
        light.intensity = intensity;
        light.range = range;
        return go;
    }

    // Dark, smooth, slightly metallic URP Lit for pond water.
    public static Material WaterMaterial(Color deep, float smoothness)
    {
        Shader sh = Shader.Find("Universal Render Pipeline/Lit");
        Material m = new Material(sh);
        m.color = deep;
        m.SetColor("_BaseColor", deep);
        m.SetFloat("_Smoothness", smoothness);
        m.SetFloat("_Metallic", 0.35f);
        return m;
    }

    // Realtime probe so the pond catches lantern highlights (no bake needed).
    // Resize/reposition from the Scene view, or call again after edits.
    public static ReflectionProbe AddReflectionProbe(Vector3 centre, Vector3 size,
        int resolution)
    {
        GameObject go = new GameObject("ReflectionProbe");
        go.transform.position = centre;
        ReflectionProbe probe = go.AddComponent<ReflectionProbe>();
        probe.mode = ReflectionProbeMode.Realtime;
        probe.importance = 1;
        probe.resolution = resolution;
        probe.boxProjection = true;
        probe.center = Vector3.zero;
        probe.size = size;
        return probe;
    }

    // ----------------------------------------------------------------
    // Sky, ambient, sun, fog.
    // ----------------------------------------------------------------

    // Dusk gradient sky. Writes Assets/Looks/GradientSky.shader on first
    // call; the custom gradient is used once the shader has compiled
    // (call again after recompile). Falls back to Skybox/Procedural when
    // the custom shader is not yet compiled. Sets ambient + sun light.
    public static void SetSky(Color zenith, Color horizon, Color ground,
        float sunElevation, Color sunColor)
    {
        EnsureFolder("Assets/Looks");
        string shaderPath = Path.Combine(Application.dataPath, "Looks", "GradientSky.shader");
        try
        {
            File.WriteAllText(shaderPath, GradientSkySource());
        }
        catch
        {
        }
        AssetDatabase.Refresh();

        Material sky = null;
        Shader grad = Shader.Find("Custom/GradientSky");
        if (grad != null)
        {
            sky = new Material(grad);
            sky.SetColor("_TopColor", zenith);
            sky.SetColor("_HorizonColor", horizon);
            sky.SetColor("_BottomColor", ground);
            float elev = sunElevation * Mathf.Deg2Rad;
            float azim = 35f * Mathf.Deg2Rad;
            Vector3 dir = new Vector3(
                Mathf.Cos(elev) * Mathf.Sin(azim),
                Mathf.Sin(elev),
                -Mathf.Cos(elev) * Mathf.Cos(azim));
            sky.SetVector("_SunDir", dir);
            sky.SetColor("_SunColor", sunColor);
            sky.SetFloat("_SunSize", 0.02f);
        }
        else
        {
            Shader proc = Shader.Find("Skybox/Procedural");
            if (proc != null)
            {
                sky = new Material(proc);
                sky.SetFloat("_Exposure", 1.0f);
                sky.SetFloat("_SunSize", 0.06f);
            }
        }
        if (sky != null)
            RenderSettings.skybox = sky;

        RenderSettings.ambientMode = AmbientMode.Skybox;
        RenderSettings.ambientSkyColor = zenith;
        RenderSettings.ambientEquatorColor = horizon;
        RenderSettings.ambientGroundColor = ground;
        RenderSettings.ambientIntensity = 1.0f;

        Light sun = null;
        Light[] lights = Object.FindObjectsByType<Light>(
            FindObjectsInactive.Exclude, FindObjectsSortMode.None);
        if (lights != null)
        {
            for (int i = 0; i < lights.Length; i++)
            {
                if (lights[i] != null && lights[i].type == LightType.Directional)
                {
                    sun = lights[i];
                    break;
                }
            }
        }
        if (sun == null)
        {
            GameObject sunGo = new GameObject("VisualKit_Sun");
            sun = sunGo.AddComponent<Light>();
            sun.type = LightType.Directional;
        }
        sun.transform.rotation = Quaternion.Euler(90f - sunElevation, -35f, 0f);
        sun.color = sunColor;
        sun.intensity = 1.2f;
    }

    // Exponential-squared fog for depth at dusk.
    public static void SetFog(Color colour, float density)
    {
        RenderSettings.fog = true;
        RenderSettings.fogMode = FogMode.ExponentialSquared;
        RenderSettings.fogColor = colour;
        RenderSettings.fogDensity = density;
    }

    // ----------------------------------------------------------------
    // Scatter: clone a prefab into a seeded ring around a centre.
    // avoidCentreRadius.x = inner clearance (e.g. keep the pagoda
    // platform clear), avoidCentreRadius.y = outer ring radius
    // (clamped to radius). Set y = 0 to use the full radius.
    // ----------------------------------------------------------------
    public static void Scatter(GameObject prefab, int count, int seed,
        Vector3 centre, float radius, float minScale, float maxScale,
        Vector2 avoidCentreRadius)
    {
        if (prefab == null || count <= 0)
            return;
        Random.InitState(seed);
        float inner = avoidCentreRadius.x > 0f ? avoidCentreRadius.x : 0f;
        float outer = avoidCentreRadius.y > 0f ? avoidCentreRadius.y : radius;
        if (outer > radius)
            outer = radius;
        if (inner > outer)
            inner = outer;
        for (int i = 0; i < count; i++)
        {
            float angle = Random.Range(0f, Mathf.PI * 2f);
            float t = Random.Range(0f, 1f);
            float dist = Mathf.Lerp(inner, outer, Mathf.Sqrt(t));
            Vector3 pos = centre + new Vector3(
                Mathf.Cos(angle) * dist, 0f, Mathf.Sin(angle) * dist);
            Quaternion rot = Quaternion.Euler(0f, Random.Range(0f, 360f), 0f);
            GameObject instance = (GameObject)Object.Instantiate(prefab, pos, rot);
            float s = Random.Range(minScale, maxScale);
            instance.transform.localScale = prefab.transform.localScale * s;
            instance.name = prefab.name + "_" + i;
        }
    }

    // ----------------------------------------------------------------
    // Helpers.
    // ----------------------------------------------------------------

    private static void BuildLook(VolumeProfile profile,
        float bloomThreshold, float bloomIntensity, float bloomScatter,
        float vignetteIntensity, float vignetteSmoothness, TonemappingMode toneMode,
        float exposure, float contrast, float saturation, Color filter,
        float grain, bool useBokeh, float focusDistance)
    {
        Bloom bloom = profile.Add<Bloom>();
        bloom.threshold.Override(bloomThreshold);
        bloom.intensity.Override(bloomIntensity);
        bloom.scatter.Override(bloomScatter);

        Vignette vignette = profile.Add<Vignette>();
        vignette.intensity.Override(vignetteIntensity);
        vignette.smoothness.Override(vignetteSmoothness);

        Tonemapping tonemapping = profile.Add<Tonemapping>();
        tonemapping.mode.Override(toneMode);

        ColorAdjustments ca = profile.Add<ColorAdjustments>();
        ca.postExposure.Override(exposure);
        ca.contrast.Override(contrast);
        ca.saturation.Override(saturation);
        ca.colorFilter.Override(filter);

        FilmGrain fg = profile.Add<FilmGrain>();
        fg.intensity.Override(grain);

        if (useBokeh)
        {
            DepthOfField dof = profile.Add<DepthOfField>();
            dof.mode.Override(DepthOfFieldMode.Bokeh);
            dof.focusDistance.Override(focusDistance);
        }
    }

    private static Volume GetOrCreateVolume()
    {
        GameObject go = GameObject.Find("VisualKit_Volume");
        if (go == null)
            go = new GameObject("VisualKit_Volume");
        Volume v = go.GetComponent<Volume>();
        if (v == null)
            v = go.AddComponent<Volume>();
        return v;
    }

    private static void EnablePostProcessingOnMainCamera()
    {
        Camera cam = Camera.main;
        if (cam == null)
        {
            Camera[] cams = Object.FindObjectsByType<Camera>(
                FindObjectsInactive.Include, FindObjectsSortMode.None);
            if (cams != null && cams.Length > 0)
                cam = cams[0];
        }
        if (cam == null)
            return;
        UniversalAdditionalCameraData data = cam.GetUniversalAdditionalCameraData();
        data.renderPostProcessing = true;
        EditorUtility.SetDirty(cam);
    }

    private static void EnsureFolder(string path)
    {
        string[] parts = path.Split('/');
        string cur = parts[0];
        for (int i = 1; i < parts.Length; i++)
        {
            string next = cur + "/" + parts[i];
            if (!AssetDatabase.IsValidFolder(next))
                AssetDatabase.CreateFolder(cur, parts[i]);
            cur = next;
        }
    }

    // Dusk gradient skybox shader; SetSky writes it under Assets/Looks.
    private static string GradientSkySource()
    {
        return @"Shader ""Custom/GradientSky""
{
    Properties
    {
        _TopColor (""Top Color"", Color) = (0.02, 0.05, 0.15, 1.0)
        _HorizonColor (""Horizon Color"", Color) = (0.95, 0.42, 0.16, 1.0)
        _BottomColor (""Bottom Color"", Color) = (0.03, 0.02, 0.03, 1.0)
        _SunDir (""Sun Direction"", Vector) = (0.0, 0.1, -1.0, 0.0)
        _SunColor (""Sun Color"", Color) = (1.0, 0.7, 0.4, 1.0)
        _SunSize (""Sun Size"", Float) = 0.02
    }
    SubShader
    {
        Tags { ""Queue""=""Background"" ""RenderType""=""Background"" ""PreviewType""=""Skybox"" ""IgnoreProjector""=""True"" }
        Cull Off ZWrite Off
        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include ""UnityCG.cginc""
            struct appdata_t
            {
                float4 vertex : POSITION;
            };
            struct v2f
            {
                float4 pos : SV_POSITION;
                float3 dir : TEXCOORD0;
            };
            uniform float4 _TopColor;
            uniform float4 _HorizonColor;
            uniform float4 _BottomColor;
            uniform float4 _SunDir;
            uniform float4 _SunColor;
            uniform float _SunSize;
            v2f vert(appdata_t v)
            {
                v2f o;
                o.pos = UnityObjectToClipPos(v.vertex);
                o.dir = v.vertex.xyz;
                return o;
            }
            float4 frag(v2f i) : SV_Target
            {
                float3 d = normalize(i.dir);
                float h = d.y;
                float3 col;
                if (h >= 0.0) col = lerp(_HorizonColor.rgb, _TopColor.rgb, pow(clamp(h, 0.0, 1.0), 0.6));
                else col = lerp(_HorizonColor.rgb, _BottomColor.rgb, pow(clamp(-h, 0.0, 1.0), 0.6));
                float s = dot(d, normalize(_SunDir.xyz));
                float glow = pow(max(s, 0.0), 1.0 / max(_SunSize, 0.001));
                col += _SunColor.rgb * glow * 2.0;
                return float4(col, 1.0);
            }
            ENDCG
        }
    }
    FallBack Off
}
";
    }
}
