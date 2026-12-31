
import { useCallback, useEffect, useState } from "react";
import { useApiFetch } from "../authContext";
import {
  formatBytes,
  formatDate,
  getFileIcon,
  getErrorMessage,
} from "../utils";
import "./Trash.css";

export default function TrashPage() {
  const apiFetch = useApiFetch();

  const [files, setFiles] = useState([]);
  const [loading, setLoading] = useState(true);
  const [restoringId, setRestoringId] = useState(null);
  const [deletingId, setDeletingId] = useState(null);
  const [search, setSearch] = useState("");
  const [message, setMessage] = useState(null);

  // =====================================================
  // 1. LOAD TRASH
  // =====================================================

  const loadTrash = useCallback(async () => {
    setLoading(true);
    setMessage(null);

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

  // =====================================================
  // 2. RESTORE FILE
  // =====================================================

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

  // =====================================================
  // 3. PERMANENTLY DELETE FILE
  // =====================================================

  const handlePermanentDelete = async (file) => {
    const confirmed = window.confirm(
      `Bạn có chắc chắn muốn XÓA VĨNH VIỄN "${file.file_name}" không?\n\n` +
      "Nội dung tập tin trên Cloud sẽ bị xóa và không thể khôi phục!"
    );

    if (!confirmed) return;

    setDeletingId(file.file_id);
    setMessage(null);

    try {
      const response = await apiFetch(
        `/api/files/trash/${encodeURIComponent(file.file_id)}/permanent`,
        { method: "DELETE" }
      );

      if (!response.ok) {
        throw new Error(await getErrorMessage(response));
      }

      setFiles((current) =>
        current.filter((item) => item.file_id !== file.file_id)
      );

      setMessage({
        type: "success",
        text: `Đã xóa vĩnh viễn "${file.file_name}".`,
      });
    } catch (error) {
      setMessage({
        type: "error",
        text: error.message,
      });
    } finally {
      setDeletingId(null);
    }
  };

  // =====================================================
  // 4. SEARCH
  // =====================================================

  const filteredFiles = files.filter((file) =>
    file.file_name.toLowerCase().includes(search.toLowerCase())
  );

  // =====================================================
  // 5. RENDER
  // =====================================================

  return (
    <div className="page-content trash-page">
      <div className="page-intro">
        <div>
          <h2>Thùng rác</h2>
          <p>
            Các tập tin bạn đã xóa. Bạn có thể khôi phục
            hoặc xóa vĩnh viễn.
          </p>
        </div>

        <div className="file-count">
          {files.length} tập tin
        </div>
      </div>

      {/* NOTIFICATION */}
      {message && (
        <div className={`message ${message.type}`}>
          <span>
            {message.type === "success" ? "✓" : "!"}
          </span>

          {message.text}

          <button onClick={() => setMessage(null)}>
            ×
          </button>
        </div>
      )}

      {/* TRASH TABLE */}
      <section className="trash-card">
        <div className="trash-heading">
          <div>
            <h3>Tập tin đã xóa</h3>
            <p>
              Tập tin vẫn được giữ trên Cloud cho đến khi
              bị xóa vĩnh viễn.
            </p>
          </div>

          <div className="trash-tools">
            <div className="search-box">
              <span>⌕</span>

              <input
                type="text"
                placeholder="Tìm kiếm tập tin..."
                value={search}
                onChange={(event) =>
                  setSearch(event.target.value)
                }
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
                filteredFiles.map((file) => {
                  const isRestoring =
                    restoringId === file.file_id;

                  const isDeleting =
                    deletingId === file.file_id;

                  const isProcessing =
                    isRestoring || isDeleting;

                  return (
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

                      <td>
                        {formatBytes(file.size_bytes)}
                      </td>

                      <td>
                        {formatDate(file.deleted_at)}
                      </td>

                      <td>
                        <div className="trash-actions">
                          <button
                            className="restore-button"
                            disabled={isProcessing}
                            onClick={() => handleRestore(file)}
                            title="Khôi phục tập tin"
                          >
                            {isRestoring
                              ? "Đang khôi phục..."
                              : "↶ Khôi phục"}
                          </button>

                          <button
                            className="permanent-delete-button"
                            disabled={isProcessing}
                            onClick={() =>
                              handlePermanentDelete(file)
                            }
                            title="Xóa vĩnh viễn tập tin"
                          >
                            {isDeleting
                              ? "Đang xóa..."
                              : "× Xóa vĩnh viễn"}
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>

        {/* TABLE FOOTER */}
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
