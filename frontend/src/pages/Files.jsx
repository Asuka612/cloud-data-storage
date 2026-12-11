import { useRef, useState } from "react";
import { formatBytes, formatDate, getFileIcon } from "../utils";
import "./Files.css";

function UploadPanel({ onUpload, uploading }) {
  const [selectedFile, setSelectedFile] = useState(null);
  const [dragging, setDragging] = useState(false);
  const inputRef = useRef(null);

  const selectFile = (file) => {
    if (file) setSelectedFile(file);
  };

  const submitUpload = async () => {
    if (!selectedFile) return;

    const success = await onUpload(selectedFile);

    if (success) {
      setSelectedFile(null);
      if (inputRef.current) inputRef.current.value = "";
    }
  };

  return (
    <section className="upload-card">
      <div className="section-heading">
        <div>
          <h3>Tải tập tin lên Cloud</h3>
          <p>Chọn tập tin từ máy tính để lưu trữ trực tuyến.</p>
        </div>
        <span className="upload-cloud-icon">☁</span>
      </div>

      <div
        className={`drop-zone ${dragging ? "dragging" : ""}`}
        onDragOver={(event) => {
          event.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(event) => {
          event.preventDefault();
          setDragging(false);
          selectFile(event.dataTransfer.files[0]);
        }}
        onClick={() => inputRef.current?.click()}
      >
        <input
          ref={inputRef}
          type="file"
          hidden
          onChange={(event) => selectFile(event.target.files[0])}
        />

        <div className="upload-icon">↑</div>
        <strong>Kéo và thả tập tin vào đây</strong>
        <span>hoặc nhấn để chọn tập tin từ máy tính</span>
        <small>Hỗ trợ các định dạng tập tin thông thường</small>
      </div>

      {selectedFile && (
        <div className="selected-file">
          <span>{getFileIcon(selectedFile.name)}</span>
          <div>
            <strong>{selectedFile.name}</strong>
            <small>{formatBytes(selectedFile.size)}</small>
          </div>
          <button
            className="remove-selection"
            onClick={() => {
              setSelectedFile(null);
              if (inputRef.current) inputRef.current.value = "";
            }}
          >
            ×
          </button>
        </div>
      )}

      <div className="upload-footer">
        <span>
          {selectedFile
            ? `Đã chọn: ${selectedFile.name}`
            : "Chưa chọn tập tin"}
        </span>

        <button
          className="primary-button"
          onClick={submitUpload}
          disabled={!selectedFile || uploading}
        >
          {uploading ? "Đang tải lên..." : "↑  Tải lên Cloud"}
        </button>
      </div>
    </section>
  );
}

function FilesTable({ files, loading, onDownload, onDelete }) {
  const [search, setSearch] = useState("");

  const filteredFiles = files.filter((file) =>
    file.file_name.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <section className="files-card">
      <div className="files-heading">
        <div>
          <h3>Tất cả tập tin</h3>
          <p>Danh sách các tập tin đang được lưu trữ.</p>
        </div>

        <div className="search-box">
          <span>⌕</span>
          <input
            type="text"
            placeholder="Tìm kiếm tập tin..."
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />
        </div>
      </div>

      <div className="table-wrapper">
        <table>
          <thead>
            <tr>
              <th>TÊN TẬP TIN</th>
              <th>ĐỊNH DẠNG</th>
              <th>DUNG LƯỢNG</th>
              <th>NGÀY TẢI LÊN</th>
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
                  <div className="empty-icon">▤</div>
                  <strong>Chưa có tập tin nào</strong>
                  <span>
                    {search
                      ? "Không tìm thấy tập tin phù hợp."
                      : "Hãy tải tập tin đầu tiên lên Cloud."}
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
                  <td>{formatDate(file.uploaded_at)}</td>

                  <td>
                    <div className="file-actions">
                      <button
                        title="Tải xuống"
                        className="action-download"
                        onClick={() => onDownload(file)}
                      >
                        ↓
                      </button>

                      <button
                        title="Xóa tập tin"
                        className="action-delete"
                        onClick={() => onDelete(file)}
                      >
                        ×
                      </button>
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      <div className="table-footer">
        <span>
          Hiển thị {filteredFiles.length} / {files.length} tập tin
        </span>
        <span>Cloud Data Storage</span>
      </div>
    </section>
  );
}

export default function FilesPage({
  files,
  loading,
  uploading,
  onUpload,
  onDownload,
  onDelete,
}) {
  return (
    <div className="page-content">
      <div className="page-intro">
        <div>
          <h2>Quản lý tập tin</h2>
          <p>
            Tải lên, tìm kiếm, tải xuống và xóa các tập tin của bạn.
          </p>
        </div>

        <div className="file-count">
          {files.length} tập tin
        </div>
      </div>

      <UploadPanel onUpload={onUpload} uploading={uploading} />

      <FilesTable
        files={files}
        loading={loading}
        onDownload={onDownload}
        onDelete={onDelete}
      />
    </div>
  );
}
