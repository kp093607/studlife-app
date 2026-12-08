import React, { useEffect, useState } from "react";
import { useDispatch } from "react-redux";
import { Lock, Plus, Send, Users } from "lucide-react";
import apiClient, { extractErrorMessage } from "../services/apiClient";
import { pushToast } from "../store/uiSlice";

export default function GroupStudyPage() {
  const dispatch = useDispatch();
  const [groups, setGroups] = useState([]);
  const [activeGroup, setActiveGroup] = useState(null);
  const [messages, setMessages] = useState([]);
  const [materials, setMaterials] = useState([]);
  const [tasks, setTasks] = useState([]);
  const [inviteInput, setInviteInput] = useState("");
  const [createForm, setCreateForm] = useState({ name: "", subject_name: "", description: "", is_public: false });
  const [msgText, setMsgText] = useState("");
  const [msgType, setMsgType] = useState("discussion");
  const [matTitle, setMatTitle] = useState("");
  const [matUrl, setMatUrl] = useState("");
  const [taskTitle, setTaskTitle] = useState("");

  const loadGroups = async () => {
    const res = await apiClient.get("/groups/");
    const list = res.data.results || res.data || [];
    setGroups(list);
    if (list.length && !activeGroup) setActiveGroup(list[0]);
  };

  const loadGroupDetails = async (g) => {
    if (!g || !g.is_member) {
      setMessages([]);
      setMaterials([]);
      setTasks([]);
      return;
    }
    const [mRes, matRes, tRes] = await Promise.all([
      apiClient.get(`/groups/${g.id}/messages/`),
      apiClient.get(`/groups/${g.id}/materials/`),
      apiClient.get(`/groups/${g.id}/tasks/`),
    ]);
    setMessages(mRes.data || []);
    setMaterials(matRes.data || []);
    setTasks(tRes.data || []);
  };

  useEffect(() => {
    loadGroups();
  }, []);

  useEffect(() => {
    if (activeGroup) loadGroupDetails(activeGroup);
  }, [activeGroup?.id, activeGroup?.is_member]);

  const createGroup = async (e) => {
    e.preventDefault();
    const res = await apiClient.post("/groups/", createForm);
    setGroups([res.data, ...groups]);
    setActiveGroup(res.data);
    setCreateForm({ name: "", subject_name: "", description: "", is_public: false });
  };

  const joinByCode = async (e) => {
    e.preventDefault();
    try {
      const res = await apiClient.post("/groups/join_by_code/", { invite_code: inviteInput });
      dispatch(pushToast({ type: "success", message: `Joined ${res.data.name}` }));
      setInviteInput("");
      loadGroups();
      setActiveGroup(res.data);
    } catch (err) {
      dispatch(pushToast({ type: "error", message: extractErrorMessage(err) }));
    }
  };

  const sendMessage = async (e) => {
    e.preventDefault();
    if (!msgText.trim() || !activeGroup) return;
    await apiClient.post(`/groups/${activeGroup.id}/messages/`, { content: msgText, message_type: msgType });
    setMsgText("");
    loadGroupDetails(activeGroup);
  };

  const shareMaterial = async (e) => {
    e.preventDefault();
    if (!matTitle.trim() || !activeGroup) return;
    await apiClient.post(`/groups/${activeGroup.id}/materials/`, { title: matTitle, resource_url: matUrl });
    setMatTitle("");
    setMatUrl("");
    loadGroupDetails(activeGroup);
  };

  const addTask = async (e) => {
    e.preventDefault();
    if (!taskTitle.trim() || !activeGroup) return;
    await apiClient.post(`/groups/${activeGroup.id}/tasks/`, { title: taskTitle });
    setTaskTitle("");
    loadGroupDetails(activeGroup);
  };

  return (
    <div className="row g-3">
      <div className="col-lg-4">
        <div className="sl-card d-flex flex-column gap-3">
          <h1 className="h5 mb-0 d-flex align-items-center gap-2"><Users size={18} style={{ color: "var(--sl-teal)" }} /> Group Study</h1>

          <form onSubmit={joinByCode} className="d-flex gap-2">
            <input className="form-control form-control-sm" placeholder="Enter Invite Code..." value={inviteInput} onChange={(e) => setInviteInput(e.target.value)} />
            <button type="submit" className="sl-btn-outline btn-sm text-nowrap">Join</button>
          </form>

          <form onSubmit={createGroup} className="sl-card-muted d-flex flex-column gap-2">
            <div className="small fw-semibold">Create Study Group</div>
            <input className="form-control form-control-sm" required placeholder="Group name" value={createForm.name} onChange={(e) => setCreateForm({ ...createForm, name: e.target.value })} />
            <input className="form-control form-control-sm" placeholder="Subject" value={createForm.subject_name} onChange={(e) => setCreateForm({ ...createForm, subject_name: e.target.value })} />
            <label className="small"><input type="checkbox" className="form-check-input me-2" checked={createForm.is_public} onChange={(e) => setCreateForm({ ...createForm, is_public: e.target.checked })} /> Public Group</label>
            <button type="submit" className="sl-btn-primary btn-sm"><Plus size={14} /> Create</button>
          </form>

          <div className="d-flex flex-column gap-2">
            {groups.map((g) => (
              <button
                key={g.id}
                type="button"
                onClick={() => setActiveGroup(g)}
                className="btn btn-sm text-start p-2 border"
                style={{
                  backgroundColor: activeGroup?.id === g.id ? "var(--sl-teal-soft)" : "var(--sl-surface-muted)",
                  color: "var(--sl-text)",
                }}
              >
                <div className="d-flex justify-content-between">
                  <span className="fw-semibold">{g.name}</span>
                  {!g.is_public && <Lock size={13} />}
                </div>
                <div className="text-muted" style={{ fontSize: "0.74rem" }}>{g.subject_name || "General"} • {g.member_count} member(s)</div>
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="col-lg-8">
        {!activeGroup ? (
          <div className="sl-card text-center py-5 text-muted">Create a group or join with an invite code.</div>
        ) : !activeGroup.is_member ? (
          <div className="sl-card text-center py-5">
            <h2 className="h5">{activeGroup.name}</h2>
            <p className="text-muted small">{activeGroup.description || "Public study group"}</p>
            <button
              type="button"
              className="sl-btn-primary"
              onClick={async () => {
                await apiClient.post(`/groups/${activeGroup.id}/join/`);
                loadGroups();
                setActiveGroup({ ...activeGroup, is_member: true });
              }}
            >
              Join Group
            </button>
          </div>
        ) : (
          <div className="sl-card d-flex flex-column gap-3">
            <div className="d-flex flex-wrap justify-content-between align-items-center border-bottom pb-2">
              <div>
                <h2 className="h5 mb-0">{activeGroup.name}</h2>
                <div className="small text-muted">{activeGroup.subject_name}</div>
              </div>
              {activeGroup.invite_code && <span className="sl-badge-gold">Invite Code: {activeGroup.invite_code}</span>}
            </div>

            <div className="d-flex flex-column gap-2" style={{ maxHeight: 240, overflowY: "auto" }}>
              {messages.map((m) => (
                <div key={m.id} className="sl-card-muted py-2 px-3 small">
                  <div className="d-flex justify-content-between">
                    <strong>{m.author_name}</strong>
                    <span className="sl-badge-teal text-capitalize">{m.message_type}</span>
                  </div>
                  <div className="mt-1">{m.content}</div>
                </div>
              ))}
            </div>

            <form onSubmit={sendMessage} className="d-flex gap-2">
              <select className="form-select form-select-sm w-auto" value={msgType} onChange={(e) => setMsgType(e.target.value)}>
                <option value="discussion">Discussion</option>
                <option value="doubt">Doubt</option>
                <option value="announcement">Announcement</option>
              </select>
              <input className="form-control form-control-sm" placeholder="Post a message or doubt..." value={msgText} onChange={(e) => setMsgText(e.target.value)} />
              <button type="submit" className="sl-btn-primary btn-sm"><Send size={14} /></button>
            </form>

            <div className="row g-3 pt-2 border-top">
              <div className="col-md-6">
                <h3 className="h6">Shared Materials</h3>
                <form onSubmit={shareMaterial} className="d-flex gap-1 mb-2">
                  <input className="form-control form-control-sm" placeholder="Title" value={matTitle} onChange={(e) => setMatTitle(e.target.value)} />
                  <input className="form-control form-control-sm" placeholder="URL" value={matUrl} onChange={(e) => setMatUrl(e.target.value)} />
                  <button type="submit" className="sl-btn-outline btn-sm">Add</button>
                </form>
                {materials.map((mt) => (
                  <div key={mt.id} className="small py-1 border-bottom">{mt.title} {mt.resource_url && <a href={mt.resource_url} target="_blank" rel="noreferrer">Open</a>}</div>
                ))}
              </div>
              <div className="col-md-6">
                <h3 className="h6">Shared Tasks</h3>
                <form onSubmit={addTask} className="d-flex gap-1 mb-2">
                  <input className="form-control form-control-sm" placeholder="New group task..." value={taskTitle} onChange={(e) => setTaskTitle(e.target.value)} />
                  <button type="submit" className="sl-btn-outline btn-sm">Add</button>
                </form>
                {tasks.map((tk) => (
                  <div key={tk.id} className="small py-1 border-bottom d-flex justify-content-between">
                    <span>{tk.title}</span>
                    <button
                      type="button"
                      className="btn btn-link btn-sm p-0"
                      onClick={async () => {
                        await apiClient.patch(`/groups/${activeGroup.id}/tasks/`, { id: tk.id, status: tk.status === "done" ? "todo" : "done" });
                        loadGroupDetails(activeGroup);
                      }}
                    >
                      {tk.status}
                    </button>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
