
import { useCallback, useEffect, useState } from "react";
import { useApiFetch } from "../authContext";
import { formatBytes, formatDate, getFileIcon, getErrorMessage } from "../utils";
import "./Trash.css";

export default function TrashPage() {
  const apiFetch = useApiFetch();

  const [files, setFiles] = useState([]);
  const [loading, setLoading] = useState(true);
  const [restoringId, setRestoringId] = useState(null);
  const [search, setSearch] = useState("");
  const [message, setMessage] = useState(null);

  const loadTrash = useCallback(async () => {
    setLoading(true);

    try {
      const response = await apiFetch("/api/files/trash");

      if (!response.ok) {
        throw new Error(await getErrorMessage(response));
      }

      const result = await response.json();
      setFiles(result.data || []);
    } catch (error) {
      setMessage({
        type: "error",
        text: `Không thể tải thùng rác: ${error.message}`,
      });
    } finally {
      setLoading(false);
    }
  }, [apiFetch]);

  useEffect(() => {
    loadTrash();
  }, [loadTrash]);

  const handleRestore = async (file) => {
    const confirmed = window.confirm(
      `Bạn có muốn khôi phục "${file.file_name}" không?`
    );

    if (!confirmed) return;

    setRestoringId(file.file_id);
    setMessage(null);

    try {
      const response = await apiFetch(
        `/api/files/${encodeURIComponent(file.file_id)}/restore`,
        { method: "POST" }
      );

      if (!response.ok) {
        throw new Error(await getErrorMessage(response));
      }

      setFiles((current) =>
        current.filter((item) => item.file_id !== file.file_id)
      );

      setMessage({
        type: "success",
        text: `Đã khôi phục "${file.file_name}" thành công.`,
      });
    } catch (error) {
      setMessage({
        type: "error",
        text: error.message,
      });
    } finally {
      setRestoringId(null);
    }
  };

  const filteredFiles = files.filter((file) =>
    file.file_name.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="page-content trash-page">
      <div className="page-intro">
        <div>
          <h2>Thùng rác</h2>
          <p>
            Các tập tin bạn đã xóa. Bạn có thể khôi phục để tiếp tục sử dụng.
          </p>
        </div>

        <div className="file-count">
          {files.length} tập tin
        </div>
      </div>

      {message && (
        <div className={`message ${message.type}`}>
          <span>{message.type === "success" ? "✓" : "!"}</span>
          {message.text}
          <button onClick={() => setMessage(null)}>×</button>
        </div>
      )}

      <section className="trash-card">
        <div className="trash-heading">
          <div>
            <h3>Tập tin đã xóa</h3>
            <p>Tập tin vẫn được giữ trên Cloud cho đến khi bị xóa vĩnh viễn.</p>
          </div>

          <div className="trash-tools">
            <div className="search-box">
              <span>⌕</span>
              <input
                type="text"
                placeholder="Tìm kiếm tập tin..."
                value={search}
                onChange={(event) => setSearch(event.target.value)}
              />
            </div>

            <button
              className="trash-refresh"
              onClick={loadTrash}
              disabled={loading}
            >
              ↻ Làm mới
            </button>
          </div>
        </div>

        <div className="table-wrapper">
          <table className="trash-table">
            <thead>
              <tr>
                <th>TÊN TẬP TIN</th>
                <th>ĐỊNH DẠNG</th>
                <th>DUNG LƯỢNG</th>
                <th>NGÀY XÓA</th>
                <th>THAO TÁC</th>
              </tr>
            </thead>

            <tbody>
              {loading ? (
                <tr>
                  <td colSpan="5" className="empty-state">
                    Đang tải dữ liệu...
                  </td>
                </tr>
              ) : filteredFiles.length === 0 ? (
                <tr>
                  <td colSpan="5" className="empty-state">
                    <div className="empty-icon">♲</div>
                    <strong>
                      {search
                        ? "Không tìm thấy tập tin phù hợp"
                        : "Thùng rác đang trống"}
                    </strong>
                    <span>
                      {search
                        ? "Thử tìm kiếm bằng tên khác."
                        : "Các tập tin bạn xóa sẽ xuất hiện tại đây."}
                    </span>
                  </td>
                </tr>
              ) : (
                filteredFiles.map((file) => (
                  <tr key={file.file_id}>
                    <td>
                      <div className="file-name">
                        <span className="file-type-icon">
                          {getFileIcon(file.file_name)}
                        </span>
                        <strong>{file.file_name}</strong>
                      </div>
                    </td>

                    <td>
                      <span className="format-tag">
                        {file.mime_type || "Unknown"}
                      </span>
                    </td>

                    <td>{formatBytes(file.size_bytes)}</td>
                    <td>{formatDate(file.deleted_at)}</td>

                    <td>
                      <button
                        className="restore-button"
                        disabled={restoringId === file.file_id}
                        onClick={() => handleRestore(file)}
                      >
                        {restoringId === file.file_id
                          ? "Đang khôi phục..."
                          : "↶ Khôi phục"}
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        <div className="trash-footer">
          <span>
            Hiển thị {filteredFiles.length} / {files.length} tập tin
          </span>
          <span>Cloud Data Storage</span>
        </div>
      </section>
    </div>
  );
}
