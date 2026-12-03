"use client";

import { useCallback, useEffect, useState } from "react";

function SkillRow({ skill, state, onStateChange, onRemove, disabled }) {
  const nextState = state === "existing" ? "learning" : "existing";
  const source = skill.sources?.[0];

  return (
    <li className="flex flex-col gap-3 rounded-xl border border-gray-200 bg-white p-4 sm:flex-row sm:items-center sm:justify-between">
      <div>
        <p className="font-semibold text-gray-900">{skill.name}</p>
        <p className="mt-1 text-xs text-gray-500">
          {skill.kind === "technical" ? "Technical skill" : "Professional skill"}
          {state ? ` · ${state}` : ""}
          {typeof skill.weight === "number" ? ` · ${(skill.weight * 100).toFixed(1)}% role weight` : ""}
        </p>
        {source ? (
          <a
            href={source.source_uri}
            target="_blank"
            rel="noreferrer"
            className="mt-1 inline-block text-xs text-indigo-600 hover:underline"
          >
            {source.source_name} {source.source_release} source
          </a>
        ) : null}
      </div>
      <div className="flex flex-wrap gap-2">
        <button
          type="button"
          onClick={() => onStateChange(skill.id, nextState)}
          disabled={disabled}
          className="rounded-lg border border-indigo-200 px-3 py-1.5 text-xs font-semibold text-indigo-700 hover:bg-indigo-50 disabled:opacity-50"
        >
          {state === "existing" ? "Mark learning" : "Mark existing"}
        </button>
        {state ? (
          <button
            type="button"
            onClick={() => onRemove(skill.id)}
            disabled={disabled}
            className="rounded-lg border border-gray-200 px-3 py-1.5 text-xs font-semibold text-gray-600 hover:bg-gray-50 disabled:opacity-50"
          >
            Remove
          </button>
        ) : null}
      </div>
    </li>
  );
}

function SkillGroup({ title, skills, state, onStateChange, onRemove, disabled }) {
  return (
    <div>
      <h5 className="text-sm font-bold text-gray-800">
        {title} <span className="font-normal text-gray-500">({skills.length})</span>
      </h5>
      {skills.length === 0 ? (
        <p className="mt-2 text-sm text-gray-500">No skills in this group.</p>
      ) : (
        <ul className="mt-3 space-y-2">
          {skills.map((skill) => (
            <SkillRow
              key={skill.id}
              skill={skill}
              state={state}
              onStateChange={onStateChange}
              onRemove={onRemove}
              disabled={disabled}
            />
          ))}
        </ul>
      )}
    </div>
  );
}

export default function SkillGap({ workspaceId, api, refreshKey = 0 }) {
  const [roleOptions, setRoleOptions] = useState([]);
  const [selectedRoles, setSelectedRoles] = useState([]);
  const [gaps, setGaps] = useState([]);
  const [inventory, setInventory] = useState([]);
  const [sourceReleases, setSourceReleases] = useState([]);
  const [catalogVersion, setCatalogVersion] = useState("");
  const [roleToAdd, setRoleToAdd] = useState("");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const reload = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [catalogData, roleData, targetData, skillData] = await Promise.all([
        api.getSkillCatalog(),
        api.listCareerRoles(),
        api.getWorkspaceCareerRoles(workspaceId),
        api.getWorkspaceSkills(workspaceId),
      ]);
      const nextRoles = targetData.roles || [];
      const nextGaps = await Promise.all(
        nextRoles.map((role) => api.getWorkspaceSkillGap(workspaceId, role.id))
      );
      setRoleOptions(roleData.roles || []);
      setSelectedRoles(nextRoles);
      setGaps(nextGaps);
      setInventory(skillData.skills || []);
      setSourceReleases(catalogData.source_releases || []);
      setCatalogVersion(
        targetData.catalog_version || roleData.catalog_version || catalogData.version || ""
      );
      setRoleToAdd((roleData.roles || []).find(
        (role) => !nextRoles.some((selected) => selected.id === role.id)
      )?.id || "");
    } catch (loadError) {
      setError(loadError?.message || "Could not load Skill Gap data.");
    } finally {
      setLoading(false);
    }
  }, [api, workspaceId, refreshKey]);

  useEffect(() => {
    reload();
  }, [reload]);

  async function saveRoles(roleIds) {
    setBusy(true);
    setError("");
    try {
      await api.setWorkspaceCareerRoles(workspaceId, roleIds);
      await reload();
    } catch (saveError) {
      setError(saveError?.message || "Could not update target roles.");
    } finally {
      setBusy(false);
    }
  }

  async function updateSkillState(skillId, state) {
    setBusy(true);
    setError("");
    try {
      await api.setWorkspaceSkillState(workspaceId, skillId, state);
      await reload();
    } catch (saveError) {
      setError(saveError?.message || "Could not update skill progress.");
    } finally {
      setBusy(false);
    }
  }

  async function removeSkill(skillId) {
    setBusy(true);
    setError("");
    try {
      await api.deleteWorkspaceSkillState(workspaceId, skillId);
      await reload();
    } catch (saveError) {
      setError(saveError?.message || "Could not remove the tracked skill.");
    } finally {
      setBusy(false);
    }
  }

  const selectableRoles = roleOptions.filter(
    (role) => !selectedRoles.some((selected) => selected.id === role.id)
  );

  return (
    <section className="mx-auto mt-8 max-w-5xl px-6" aria-labelledby="skill-gap-heading">
      <div className="rounded-3xl border border-indigo-100 bg-white/90 p-6 shadow-xl backdrop-blur sm:p-8">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h3 id="skill-gap-heading" className="text-2xl font-bold text-gray-900">
              Skill Gap
            </h3>
            <p className="mt-2 max-w-3xl text-sm text-gray-600">
              Choose career targets independently. ML predictions never select or change these roles.
              Learning skills are tracked separately and do not count as completed coverage.
            </p>
            {catalogVersion ? (
              <p className="mt-2 text-xs text-gray-500">Skill catalog version {catalogVersion}</p>
            ) : null}
          </div>
        </div>

        <div className="mt-5 flex flex-col gap-3 sm:flex-row">
          <label className="sr-only" htmlFor="skill-gap-role-select">
            Select a career target
          </label>
          <select
            id="skill-gap-role-select"
            value={roleToAdd}
            onChange={(event) => setRoleToAdd(event.target.value)}
            disabled={loading || busy || selectableRoles.length === 0}
            className="min-w-0 flex-1 rounded-xl border border-gray-300 bg-white px-3 py-2.5 text-sm text-gray-800 disabled:bg-gray-100"
          >
            <option value="">
              {selectableRoles.length === 0 ? "All roles selected" : "Select a career role"}
            </option>
            {selectableRoles.map((role) => (
              <option key={role.id} value={role.id}>{role.display_name}</option>
            ))}
          </select>
          <button
            type="button"
            disabled={!roleToAdd || loading || busy}
            onClick={() => saveRoles([...selectedRoles.map((role) => role.id), roleToAdd])}
            className="rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            Add career target
          </button>
        </div>

        {error ? (
          <p role="alert" className="mt-4 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            {error}
          </p>
        ) : null}

        {loading ? (
          <p className="mt-6 text-sm text-gray-500">Loading Skill Gap...</p>
        ) : selectedRoles.length === 0 ? (
          <p className="mt-6 rounded-xl bg-gray-50 p-4 text-sm text-gray-600">
            Select one or more roles to see weighted coverage and required skill counts.
          </p>
        ) : (
          <div className="mt-6 space-y-6">
            {gaps.map((gap) => (
              <article key={gap.role.id} className="rounded-2xl border border-gray-200 bg-gray-50 p-5">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <h4 className="text-lg font-bold text-gray-900">{gap.role.display_name}</h4>
                    <p className="mt-1 text-xs text-gray-600">
                      {gap.role.source.match_kind === "proxy" ? "Curated occupation proxy" : "Direct occupation match"}
                      {" · "}{gap.role.source.match_notes}
                    </p>
                    <a
                      href={gap.role.source.source_uri}
                      target="_blank"
                      rel="noreferrer"
                      className="mt-1 inline-block text-xs text-indigo-600 hover:underline"
                    >
                      {gap.role.source.source_name} {gap.role.source.source_release}
                    </a>
                  </div>
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => saveRoles(selectedRoles.filter((role) => role.id !== gap.role.id).map((role) => role.id))}
                    className="rounded-lg border border-gray-300 bg-white px-3 py-1.5 text-xs font-semibold text-gray-700 hover:bg-gray-100 disabled:opacity-50"
                  >
                    Remove role
                  </button>
                </div>

                <div className="mt-4 grid gap-3 sm:grid-cols-2">
                  <div className="rounded-xl bg-white p-4">
                    <p className="text-xs font-semibold uppercase tracking-wide text-gray-500">
                      Weighted coverage
                    </p>
                    <p className="mt-1 text-2xl font-bold text-indigo-700">
                      {gap.weighted_coverage_pct.toFixed(1)}%
                    </p>
                    <div className="mt-2 h-2 overflow-hidden rounded-full bg-gray-200">
                      <div
                        className="h-full rounded-full bg-indigo-600"
                        style={{ width: `${Math.min(100, Math.max(0, gap.weighted_coverage_pct))}%` }}
                      />
                    </div>
                  </div>
                  <div className="rounded-xl bg-white p-4">
                    <p className="text-xs font-semibold uppercase tracking-wide text-gray-500">
                      Skills confirmed
                    </p>
                    <p className="mt-1 text-2xl font-bold text-gray-900">
                      {gap.counts.existing} of {gap.counts.total} skills
                    </p>
                    <p className="mt-1 text-xs text-gray-500">
                      {gap.counts.learning} learning · {gap.counts.missing} missing
                    </p>
                  </div>
                </div>
                <p className="mt-3 text-xs text-gray-600">
                  Weighted learning: {(gap.weighted_learning_pct ?? 0).toFixed(1)}% · Weighted missing:{" "}
                  {(gap.weighted_missing_pct ?? 0).toFixed(1)}%
                </p>

                <div className="mt-5 space-y-5">
                  <SkillGroup
                    title="Existing"
                    skills={gap.existing}
                    state="existing"
                    onStateChange={updateSkillState}
                    onRemove={removeSkill}
                    disabled={busy}
                  />
                  <SkillGroup
                    title="Currently learning"
                    skills={gap.learning}
                    state="learning"
                    onStateChange={updateSkillState}
                    onRemove={removeSkill}
                    disabled={busy}
                  />
                  <SkillGroup
                    title="Missing"
                    skills={gap.missing}
                    onStateChange={updateSkillState}
                    onRemove={removeSkill}
                    disabled={busy}
                  />
                </div>
              </article>
            ))}
          </div>
        )}

        {inventory.length > 0 ? (
          <div className="mt-8 border-t border-gray-200 pt-5">
            <h4 className="text-base font-bold text-gray-900">My tracked skills</h4>
            <ul className="mt-3 flex flex-wrap gap-2">
              {inventory.map((skill) => (
                <li
                  key={skill.id}
                  className="flex items-center gap-2 rounded-full border border-gray-200 bg-gray-50 px-3 py-1.5 text-xs text-gray-700"
                >
                  <span>{skill.name} · {skill.state}</span>
                  <button
                    type="button"
                    onClick={() => removeSkill(skill.id)}
                    disabled={busy}
                    aria-label={`Remove ${skill.name}`}
                    className="font-bold text-gray-500 hover:text-red-600 disabled:opacity-50"
                  >
                    ×
                  </button>
                </li>
              ))}
            </ul>
          </div>
        ) : null}

        {sourceReleases.length > 0 ? (
          <details className="mt-6 border-t border-gray-200 pt-4">
            <summary className="cursor-pointer text-sm font-semibold text-gray-700">
              Catalog sources and licensing
            </summary>
            <div className="mt-3 space-y-3">
              {sourceReleases.map((source) => (
                <div key={`${source.source_name}-${source.release}`} className="text-xs text-gray-600">
                  <p className="font-semibold text-gray-800">
                    {source.source_name} {source.release}
                  </p>
                  <p className="mt-1">{source.attribution}</p>
                  <a
                    href={source.license_url}
                    target="_blank"
                    rel="noreferrer"
                    className="mt-1 inline-block text-indigo-600 hover:underline"
                  >
                    {source.license}
                  </a>
                  {source.trademark_notice ? <p className="mt-1">{source.trademark_notice}</p> : null}
                </div>
              ))}
            </div>
          </details>
        ) : null}
      </div>
    </section>
  );
}
